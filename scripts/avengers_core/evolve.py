"""Safe self-improving evolution loop (`avengers evolve`) with log analysis, ToxicSkills scan & locked tuning/held-out evals."""

import json
import os
import re
import subprocess
import sys

from .contracts import ToolResult, resolve_state_dir
from .quarantine import BIDI_ZW_RE, INJECTION_RE, safe_git_cmd, safe_rel_path
from .security_verify import sha256_file

EXFIL_RE = re.compile(
    r"(?i)(?:\b(?:curl|wget|nc|os\.system|os\.popen|subprocess\.(?:Popen|run|call)|__import__|socket|ctypes|importlib)\b|\b(?:eval|exec)\s*\()"
)
SCAN_EXTS = (".md", ".py", ".sh", ".json", ".txt", ".yaml", ".yml", ".toml", ".js")


def scan_toxic_skills(proposals_dir: str) -> ToolResult:
    """Static quarantine scan for prompt-injection, exfiltration, and hidden Unicode."""
    if not os.path.isdir(proposals_dir):
        return ToolResult(ok=True, data={"scanned": 0, "toxic": []})
    toxic = []
    scanned = 0
    for root, _, files in os.walk(proposals_dir, followlinks=False):
        for fn in sorted(files):
            if not fn.lower().endswith(SCAN_EXTS):
                continue
            p = os.path.join(root, fn)
            if os.path.islink(p):
                continue
            scanned += 1
            with open(p, encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            rel = os.path.relpath(p, proposals_dir)
            if INJECTION_RE.search(BIDI_ZW_RE.sub("", txt)):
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
        full = safe_rel_path(repo_root, rel)
        if os.path.isfile(full):
            hashes[rel] = sha256_file(full)
    return hashes


def analyze_mission_logs(repo_root: str) -> dict:
    """Cluster recent problems/errors from mission events and log.md."""
    state_dir = resolve_state_dir(repo_root)
    errors: dict[str, int] = {}
    mdir = os.path.join(state_dir, "missions")
    if os.path.isdir(mdir):
        for root, _, files in os.walk(mdir):
            for fn in files:
                if fn != "events.jsonl":
                    continue
                with open(
                    os.path.join(root, fn), encoding="utf-8", errors="ignore"
                ) as f:
                    for line in f:
                        try:
                            ev = json.loads(line)
                            ec = (ev.get("payload") or {}).get("error_code")
                            if ec:
                                errors[ec] = errors.get(ec, 0) + 1
                        except json.JSONDecodeError:
                            continue
    return {"error_counts": errors}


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
    if not tox.ok:
        return ToolResult(ok=False, error_code="TOXIC_SKILL_DETECTED", data=tox.data)

    protected = [
        p
        for p in (
            list(dev_tests or [])
            + list(holdout_tests or [])
            + [
                "evals/tasks.json",
                "scripts/run_eval_suite.py",
                "scripts/avengers_core/security_verify.py",
            ]
        )
        if os.path.exists(os.path.join(repo_root, p))
    ]
    pre_hashes = lock_eval_suite(repo_root, protected)
    branch = safe_git_cmd(repo_root, "branch", "--show-current").stdout.strip()
    log_analysis = analyze_mission_logs(repo_root)

    eval_summary = None
    if not dry_run and os.path.exists(
        os.path.join(hq_root, "scripts/run_eval_suite.py")
    ):
        out_tmp = os.path.join(state_dir, "evolve_eval.json")
        os.makedirs(state_dir, exist_ok=True)
        r = subprocess.run(
            [
                sys.executable,
                os.path.join(hq_root, "scripts/run_eval_suite.py"),
                out_tmp,
            ],
            cwd=hq_root,
            check=False,
            text=True,
            capture_output=True,
        )
        if r.returncode == 0 and os.path.exists(out_tmp):
            with open(out_tmp, encoding="utf-8") as f:
                eval_summary = json.load(f)

    post_hashes = lock_eval_suite(repo_root, protected)
    if pre_hashes != post_hashes:
        return ToolResult(
            ok=False,
            error_code="EVAL_TAMPERED",
            data={"pre": pre_hashes, "post": post_hashes},
        )

    results_path = os.path.join(state_dir, "results.tsv")
    os.makedirs(state_dir, exist_ok=True)
    with open(results_path, "a", encoding="utf-8") as f:
        f.write(f"dry_run={dry_run}\tbranch={branch}\ttoxic=0\tstatus=ok\n")

    return ToolResult(
        ok=True,
        data={
            "dry_run": dry_run,
            "branch": branch,
            "proposals_scanned": (tox.data or {}).get("scanned", 0),
            "toxic_flagged": [],
            "locked_tests": len(pre_hashes),
            "log_analysis": log_analysis,
            "eval_summary": eval_summary,
            "results_tsv": results_path,
        },
    )
