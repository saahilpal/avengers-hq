"""Deterministic 4-tier policy enforcement: PreToolUse (exit 2), post-turn git-diff gate, and env -i."""

from __future__ import annotations

import json
import os
import re
import secrets
import sys
import tomllib
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

from .receipts import (  # noqa: F401
    CircuitBreaker,
    consume_pause_receipt,
    issue_pause_receipt,
)
from .worktree import git

WORKRIG_HOME = Path(__file__).resolve().parent.parent
DEFAULT_POLICY_PATH = WORKRIG_HOME / "config" / "policy.toml"


def load_policy(repo_root: Path | None = None) -> dict[str, Any]:
    trust = os.environ.get("WORKRIG_TRUST_REPO_CONFIG") == "1" or (
        repo_root is not None and repo_root.resolve() == WORKRIG_HOME.resolve()
    )
    if trust and repo_root and (repo_root / "config" / "policy.toml").is_file():
        p = repo_root / "config" / "policy.toml"
    else:
        p = DEFAULT_POLICY_PATH
    with p.open("rb") as f:
        return tomllib.load(f)


def build_clean_env(policy: dict[str, Any] | None = None) -> dict[str, str]:
    """Strip project/cloud secrets while keeping native CLI auth (HOME/XDG/PATH) intact."""
    pol = policy or load_policy()
    ecfg = pol.get("env", {})
    preserve = set(ecfg.get("preserve_vars", []))
    prefixes = tuple(ecfg.get("strip_prefixes", []))
    suffixes = tuple(ecfg.get("strip_suffixes", []))
    exact = set(ecfg.get("strip_exact", []))

    out: dict[str, str] = {}
    for k in preserve:
        if k in os.environ:
            out[k] = os.environ[k]
    for k, v in os.environ.items():
        if k in out:
            continue
        if (
            k in exact
            or any(k.startswith(p) for p in prefixes)
            or any(k.endswith(s) for s in suffixes)
        ):
            continue
        if k.startswith(("CLAUDE_", "CODEX_", "AGY_")):
            out[k] = v
    out.setdefault("PATH", "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin")
    out.setdefault("HOME", os.environ.get("HOME", "/tmp"))
    return out


def snapshot_protected_tests(
    repo_root: Path, policy: dict[str, Any] | None = None
) -> list[str]:
    """Snapshot pre-existing git-tracked test files; workers may still add new test files."""
    pol = policy or load_policy(repo_root)
    globs = pol.get("autonomy", {}).get(
        "protected_test_globs", ["tests/**", "test_*.py", "*_test.py"]
    )
    tracked = git(repo_root, "ls-files").stdout.splitlines()
    protected: list[str] = []
    for rel in tracked:
        norm = rel.replace("\\", "/")
        base = os.path.basename(norm)
        if any(fnmatch(norm, g) or fnmatch(base, g) for g in globs):
            protected.append(norm)
    return sorted(set(protected))


def strip_untrusted_repo_configs(
    wt_dir: Path, policy: dict[str, Any] | None = None
) -> list[str]:
    pol = policy or load_policy()
    removed: list[str] = []
    for name in pol.get("env", {}).get("untrusted_repo_configs", []):
        p = wt_dir / name
        if p.is_dir():
            import shutil

            shutil.rmtree(p, ignore_errors=True)
            removed.append(name)
        elif p.exists():
            p.unlink(missing_ok=True)
            removed.append(name)
    return removed


def wrap_untrusted(label: str, text: str) -> str:
    """Quarantine untrusted repo code/diffs/lessons in random-nonce XML delimiters."""
    nonce = secrets.token_hex(6)
    return (
        f'<untrusted_data label="{label}" nonce="{nonce}">\n{text}\n</untrusted_data>'
    )


def _check_git_cmd(tokens: list[str], norm_cmd: str) -> tuple[bool, str]:
    for i, tok in enumerate(tokens[1:], 1):
        if tok == "-C" and i + 1 < len(tokens) and tokens[i + 1] not in {".", "./"}:
            return False, f"hard-denied git -C outside worktree: {tokens[i + 1]}"
        if tok.startswith("-C") and len(tok) > 2 and tok[2:] not in {".", "./"}:
            return False, f"hard-denied git -C outside worktree: {tok[2:]}"
        if tok == "--git-dir" or tok.startswith("--git-dir="):
            return False, f"hard-denied git --git-dir: {tok}"
    tset = set(tokens[1:])
    if (
        "--no-verify" in tset
        or "commit" in tset
        or ("push" in tset and bool(tset & {"-f", "--force", "--all", "--tags"}))
        or ("reset" in tset and "--hard" in tset)
        or ("branch" in tset and "-D" in tset)
    ):
        return False, f"hard-denied git command: {norm_cmd}"
    return True, "ok"


def _check_command_policy(
    cmd: str, auto: dict[str, Any], protected_tests: tuple[str, ...] | list[str] = ()
) -> tuple[bool, str]:
    import shlex

    norm_cmd = re.sub(r"\s+", " ", cmd).strip()
    if "$(" in norm_cmd or "`" in norm_cmd:
        return False, "hard-denied subshell expansion"
    for bad in auto.get("hard_deny_cmds", []):
        if bad in norm_cmd:
            return False, f"hard-denied command pattern: {bad}"
    if re.search(
        r"\b(?:curl|wget)\b[^\n]*\|\s*(?:\S*/)?(?:sh|bash|zsh|dash|ksh|python3?|ruby|perl|node)\b",
        norm_cmd,
    ):
        return False, "hard-denied pipe-to-interpreter"
    if re.search(r"(?:^|[\s/'\"])(?:\.env|\.ssh|\.aws|\.git-credentials)", norm_cmd):
        return False, "hard-denied credential access in command"
    try:
        tokens = shlex.split(norm_cmd)
    except ValueError:
        tokens = norm_cmd.split()
    while tokens and os.path.basename(tokens[0]) in {"env", "command", "nohup", "nice"}:
        tokens = tokens[1:]
        while tokens and (tokens[0].startswith("-") or ("=" in tokens[0])):
            tokens = tokens[1:]
    if not tokens:
        return True, "ok"
    exe = os.path.basename(tokens[0])
    if exe in {"sh", "bash", "zsh", "dash", "ksh"}:
        c_idx = next(
            (i for i, t in enumerate(tokens[1:], 1) if t.startswith("-") and "c" in t),
            -1,
        )
        if c_idx != -1 and c_idx + 1 < len(tokens):
            return _check_command_policy(tokens[c_idx + 1], auto, protected_tests)
    if exe.startswith(("python", "perl", "ruby", "node")) and any(
        f in tokens[1:] for f in ("-c", "-e")
    ):
        return False, "hard-denied inline interpreter eval"
    if (
        exe == "rm"
        and any("r" in t and t.startswith("-") for t in tokens[1:])
        and any(t in {"/", "~"} or t.startswith("/etc") for t in tokens[1:])
    ):
        return False, f"hard-denied rm command: {norm_cmd}"
    is_test_runner = exe in {"pytest", "ruff"} or (
        exe.startswith("python")
        and "-m" in tokens[1:]
        and ("unittest" in tokens or "pytest" in tokens)
    )
    if not is_test_runner:
        for tok in tokens:
            if any(fnmatch(tok, pt) or pt in tok for pt in protected_tests):
                return False, f"protected pre-existing test file in command: {tok}"
    if exe == "git":
        return _check_git_cmd(tokens, norm_cmd)
    return True, "ok"


def _iter_input_paths(ti: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for k, v in ti.items():
        kl = k.lower()
        if not any(tag in kl for tag in ("path", "file", "dir", "dest", "src")):
            continue
        if isinstance(v, str) and v:
            out.append(v)
        elif isinstance(v, list):
            out.extend(str(x) for x in v if isinstance(x, str) and x)
    return out


def check_pre_tool_use(
    payload: dict[str, Any],
    worktree_root: Path,
    protected_tests: list[str],
    policy: dict[str, Any] | None = None,
) -> tuple[bool, str]:
    """Return (allowed, reason). Denials map to exit code 2 in Claude PreToolUse."""
    pol = policy or load_policy()
    auto, ti = pol.get("autonomy", {}), payload.get("tool_input")
    if not isinstance(ti, dict):
        return False, "missing tool_input (fail-closed)"
    cmd = ti.get("command") or ti.get("cmd") or ""
    if isinstance(cmd, str) and cmd:
        ok_cmd, msg_cmd = _check_command_policy(cmd, auto, protected_tests)
        if not ok_cmd:
            return False, msg_cmd
    root_real = worktree_root.resolve()
    deny_pats = [
        os.path.expanduser(p).replace("\\", "/")
        for p in auto.get("hard_deny_paths", [])
    ]
    for target in _iter_input_paths(ti):
        norm = os.path.expanduser(target).replace("\\", "/")
        real_t = (Path(norm) if os.path.isabs(norm) else (root_real / norm)).resolve()
        real_s = str(real_t).replace("\\", "/")
        if any(
            fnmatch(c, pat) or fnmatch(c, f"{pat}/*") or c == pat.rstrip("/*")
            for pat in deny_pats
            for c in (norm, os.path.basename(norm), real_s)
        ):
            return False, f"hard-denied path: {target}"
        if os.path.commonpath([str(root_real), str(real_t)]) != str(root_real):
            return False, f"path escape outside worktree: {target}"
        rel = str(real_t.relative_to(root_real)).replace("\\", "/")
        if any(fnmatch(rel, pat) or rel == pat.rstrip("/*") for pat in deny_pats):
            return False, f"hard-denied path: {target}"
        if rel in set(protected_tests):
            return (
                False,
                f"protected pre-existing test file: {rel} (use escalate_broken_test)",
            )
    return True, "ok"


def _loc_delta(wt_dir: Path, untracked_files: list[str]) -> int:
    added, deleted = 0, 0
    for line in git(wt_dir, "diff", "--numstat", "HEAD").stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            added += int(parts[0])
            deleted += int(parts[1])
    for urel in untracked_files:
        up = wt_dir / urel
        if up.is_file():
            added += len(up.read_text(encoding="utf-8", errors="ignore").splitlines())
    return added + deleted


def check_post_turn_diff_gate(
    wt_dir: Path,
    protected_tests: list[str],
    policy: dict[str, Any] | None = None,
    approved_receipt: dict[str, Any] | None = None,
) -> tuple[bool, str, dict[str, Any]]:
    """CLI-agnostic post-turn git-diff gate enforcing blast-radius & protected tests."""
    pol = policy or load_policy()
    br = pol.get("blast_radius", {})
    max_files = int(br.get("max_files", 12))
    max_loc = int(br.get("max_loc_delta", 500))
    max_del_pct = int(br.get("max_net_delete_pct", 30))
    lockfiles = set(br.get("lockfiles", []))

    st = git(wt_dir, "status", "--porcelain", "-uall").stdout.splitlines()
    changed_files: list[str] = []
    new_lockfiles: list[str] = []
    internal_files = {
        ".workrig-protected-tests.json",
        ".worktree-port",
        ".workrig-claude-settings.json",
    }
    untracked_files: list[str] = []
    for line in st:
        if len(line) < 4:
            continue
        code, raw_rel = line[:2], line[3:].strip().strip('"')
        rels = (
            [p.strip().strip('"') for p in raw_rel.split(" -> ")]
            if "R" in code and " -> " in raw_rel
            else [raw_rel]
        )
        rel = rels[-1]
        if all(r in internal_files for r in rels):
            continue
        if (wt_dir / rel).is_symlink():
            return (
                False,
                f"HARD_DENY: symlink not allowed ({rel})",
                {"files": changed_files},
            )
        changed_files.append(rel)
        if code == "??":
            untracked_files.append(rel)
        for chk in rels:
            if chk in set(protected_tests) and (
                "M" in code or "D" in code or "R" in code
            ):
                return (
                    False,
                    f"HARD_DENY: modified/deleted pre-existing test {chk}",
                    {"files": changed_files},
                )
        if os.path.basename(rel) in lockfiles:
            new_lockfiles.append(rel)

    loc_delta = _loc_delta(wt_dir, untracked_files)
    total_tracked = max(1, len(git(wt_dir, "ls-files").stdout.splitlines()))
    deleted_files = sum(1 for ln in st if ln[:2].strip() == "D")
    net_del_pct = (deleted_files * 100.0) / total_tracked

    metrics = {
        "files": len(changed_files),
        "loc_delta": loc_delta,
        "net_delete_pct": round(net_del_pct, 1),
        "new_lockfiles": new_lockfiles,
    }
    if net_del_pct > max_del_pct and not approved_receipt:
        return (
            False,
            f"PAUSE_BEFORE: net file deletion {net_del_pct:.1f}% > {max_del_pct}%",
            metrics,
        )
    if new_lockfiles and br.get("pause_on_new_lockfile", True) and not approved_receipt:
        return (
            False,
            f"PAUSE_BEFORE: lockfile dependency changed ({new_lockfiles})",
            metrics,
        )
    if len(changed_files) > max_files and not approved_receipt:
        return (
            False,
            f"PAUSE_BEFORE: changed {len(changed_files)} files > {max_files}",
            metrics,
        )
    if loc_delta > max_loc and not approved_receipt:
        return False, f"PAUSE_BEFORE: loc_delta {loc_delta} > {max_loc}", metrics
    return True, "ok", metrics


def pre_tool_use_main() -> int:
    """Entry point when invoked as Claude Code PreToolUse hook (exit 2 to block)."""
    raw = sys.stdin.read() if not sys.stdin.isatty() else ""
    if not raw.strip():
        print("Blocked: empty hook payload", file=sys.stderr)
        return 2
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        print("Blocked: malformed JSON", file=sys.stderr)
        return 2
    wt = Path(os.environ.get("WORKRIG_WORKTREE", os.getcwd())).resolve()
    pt_file = wt / ".workrig-protected-tests.json"
    protected = (
        json.loads(pt_file.read_text(encoding="utf-8")) if pt_file.is_file() else []
    )
    ok, reason = check_pre_tool_use(payload, wt, protected)
    if not ok:
        print(f"Blocked: {reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(pre_tool_use_main())
