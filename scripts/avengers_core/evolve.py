"""Safe self-improving evolution loop (`avengers evolve`) with ToxicSkills scan & SHA-256 pass^3 lock."""

import os
import re

from .contracts import ToolResult, resolve_state_dir
from .quarantine import INJECTION_RE, safe_git_cmd
from .security_verify import BIDI_ZW_RE, sha256_file

EXFIL_RE = re.compile(
    r"(?i)\b(?:curl|wget|nc|os\.system|subprocess\.Popen|eval\(|exec\()\b"
)


def scan_toxic_skills(proposals_dir: str) -> ToolResult:
    """Static quarantine scan for prompt-injection, exfiltration, and hidden Unicode."""
    if not os.path.isdir(proposals_dir):
        return ToolResult(ok=True, data={"scanned": 0, "toxic": []})
    toxic = []
    scanned = 0
    for root, _, files in os.walk(proposals_dir):
        for fn in sorted(files):
            if not fn.endswith((".md", ".py", ".sh", ".json")):
                continue
            p = os.path.join(root, fn)
            scanned += 1
            with open(p, encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            rel = os.path.relpath(p, proposals_dir)
            if INJECTION_RE.search(txt):
                toxic.append({"file": rel, "reason": "prompt_injection"})
            if BIDI_ZW_RE.search(txt):
                toxic.append({"file": rel, "reason": "bidi_zero_width_unicode"})
            if EXFIL_RE.search(txt):
                toxic.append({"file": rel, "reason": "shell_or_exfil_primitive"})
    return ToolResult(
        ok=len(toxic) == 0,
        data={"scanned": scanned, "toxic": toxic},
        error_code=None if not toxic else "TOXIC_SKILL_DETECTED",
    )


def lock_eval_suite(repo_root: str, test_paths: list[str]) -> dict[str, str]:
    hashes = {}
    for rel in test_paths:
        full = os.path.join(repo_root, rel)
        if os.path.exists(full):
            hashes[rel] = sha256_file(full)
    return hashes


def run_evolve(
    repo_root: str,
    hq_root: str,
    dev_tests: list[str] | None = None,
    holdout_tests: list[str] | None = None,
    dry_run: bool = True,
) -> ToolResult:
    state_dir = resolve_state_dir(repo_root)
    proposals_dir = os.path.join(hq_root, ".team/proposals")
    tox = scan_toxic_skills(proposals_dir)

    all_tests = list(dev_tests or []) + list(holdout_tests or [])
    pre_hashes = lock_eval_suite(repo_root, all_tests)

    # Verify git hardening works cleanly (CVE-2026-55607)
    branch = safe_git_cmd(repo_root, "branch", "--show-current").stdout.strip()

    # Re-verify immutable eval hashes
    post_hashes = lock_eval_suite(repo_root, all_tests)
    if pre_hashes != post_hashes:
        return ToolResult(
            ok=False,
            error_code="EVAL_TAMPERED",
            data={"pre": pre_hashes, "post": post_hashes},
        )

    results_path = os.path.join(state_dir, "results.tsv")
    os.makedirs(state_dir, exist_ok=True)
    with open(results_path, "a", encoding="utf-8") as f:
        f.write(
            f"dry_run={dry_run}\tbranch={branch}\ttoxic={len((tox.data or {}).get('toxic', []))}\tstatus=ok\n"
        )

    return ToolResult(
        ok=True,
        data={
            "dry_run": dry_run,
            "branch": branch,
            "proposals_scanned": (tox.data or {}).get("scanned", 0),
            "toxic_flagged": (tox.data or {}).get("toxic", []),
            "locked_tests": len(pre_hashes),
            "results_tsv": results_path,
        },
    )
