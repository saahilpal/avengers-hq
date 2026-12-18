"""Deterministic git worktree isolation, shadow snapshots, and -pgid rollback."""

from __future__ import annotations

import contextlib
import hashlib
import os
import shutil
import signal
import subprocess
import time
from pathlib import Path

from .blackboard import get_run_briefing, update_run


def git(
    repo_root: Path, *args: str, env_extra: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin:/opt/homebrew/bin"),
        "HOME": os.environ.get("HOME", "/tmp"),
        "USER": os.environ.get("USER", "nobody"),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
    }
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", "-C", str(repo_root), *args],
        check=False,
        text=True,
        capture_output=True,
        env=env,
    )


def create_pre_ref(repo_root: Path, run_id: str) -> str:
    ref = f"refs/workrig/pre/{run_id}"
    head = git(repo_root, "rev-parse", "HEAD").stdout.strip()
    if head:
        git(repo_root, "update-ref", ref, head)
    return ref


def branch_port(branch: str) -> int:
    digest = hashlib.sha256(branch.encode("utf-8")).digest()
    return 10000 + (int.from_bytes(digest[:2], "big") % 40000)


def copy_worktree_includes(repo_root: Path, wt_dir: Path) -> list[str]:
    inc = repo_root / ".worktreeinclude"
    copied: list[str] = []
    if not inc.is_file():
        return copied
    for raw in inc.read_text(encoding="utf-8").splitlines():
        rel = raw.strip()
        if not rel or rel.startswith("#"):
            continue
        src = (repo_root / rel).resolve()
        dst = (wt_dir / rel).resolve()
        if not src.exists() or src.is_symlink():
            continue
        if os.path.commonpath([str(repo_root.resolve()), str(src)]) != str(
            repo_root.resolve()
        ):
            continue
        if os.path.commonpath([str(wt_dir.resolve()), str(dst)]) != str(
            wt_dir.resolve()
        ):
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, symlinks=False, dirs_exist_ok=True)
        else:
            shutil.copy2(src, dst)
        copied.append(rel)
    return copied


def _exclude_wt_internal(wt_dir: Path, patterns: tuple[str, ...]) -> None:
    res = git(wt_dir, "rev-parse", "--git-path", "info/exclude")
    if res.returncode != 0 or not res.stdout.strip():
        return
    exc = Path(res.stdout.strip())
    if not exc.is_absolute():
        exc = (wt_dir / exc).resolve()
    exc.parent.mkdir(parents=True, exist_ok=True)
    existing = (
        set(exc.read_text(encoding="utf-8").splitlines()) if exc.is_file() else set()
    )
    added = [p for p in patterns if p not in existing]
    if added:
        with exc.open("a", encoding="utf-8") as f:
            for p in added:
                f.write(p + "\n")


def create_worktree(repo_root: Path, run_id: str, subtask_id: str) -> Path:
    wt_dir = repo_root / ".worktrees" / f"{run_id}-{subtask_id}"
    branch = f"workrig/{run_id}-{subtask_id}"
    git(repo_root, "worktree", "prune")
    if wt_dir.exists():
        git(repo_root, "worktree", "remove", "--force", str(wt_dir))
    r = git(repo_root, "worktree", "add", "-B", branch, str(wt_dir), "HEAD")
    if r.returncode != 0:
        raise RuntimeError(f"worktree add failed: {r.stderr.strip()}")
    copy_worktree_includes(repo_root, wt_dir)
    port = branch_port(branch)
    (wt_dir / ".worktree-port").write_text(f"{port}\n", encoding="utf-8")
    _exclude_wt_internal(
        wt_dir,
        (
            ".worktree-port",
            ".workrig-protected-tests.json",
            ".workrig-claude-settings.json",
        ),
    )
    return wt_dir


def shadow_snapshot(wt_dir: Path, run_id: str, turn: int) -> str:
    """Capture per-turn git tree snapshot using a private GIT_INDEX_FILE and persist ref."""
    shadow_idx = wt_dir.parent.parent / ".workrig" / f"shadow-{run_id}.idx"
    shadow_idx.parent.mkdir(parents=True, exist_ok=True)
    env = {"GIT_INDEX_FILE": str(shadow_idx)}
    git(wt_dir, "read-tree", "HEAD", env_extra=env)
    git(wt_dir, "add", "-A", env_extra=env)
    tree = git(wt_dir, "write-tree", env_extra=env).stdout.strip()
    if shadow_idx.exists():
        shadow_idx.unlink()
    if tree:
        commit = git(
            wt_dir, "commit-tree", tree, "-m", f"shadow {run_id} turn {turn}"
        ).stdout.strip()
        if commit:
            git(
                wt_dir,
                "update-ref",
                f"refs/workrig/shadow/{run_id}/turn-{turn}",
                commit,
            )
    return f"turn-{turn}:{tree[:12]}"


def kill_process_group(pgid: int | None) -> bool:
    if not pgid or pgid <= 0:
        return False
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        return False
    deadline = time.time() + 3.0
    while time.time() < deadline:
        try:
            os.killpg(pgid, 0)
        except (ProcessLookupError, PermissionError):
            return True
        time.sleep(0.1)
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(pgid, signal.SIGKILL)
    return True


def rollback_run(repo_root: Path, run_id: str) -> dict[str, object]:
    brief = get_run_briefing(repo_root, run_id)
    if not brief:
        raise ValueError(f"Unknown run_id: {run_id}")
    run = brief["run"]
    killed = kill_process_group(run.get("pgid"))
    for sub in brief["subtasks"]:
        if sub.get("pgid") and sub.get("pgid") != run.get("pgid"):
            killed = kill_process_group(sub.get("pgid")) or killed
        wt = Path(sub["worktree_path"])
        if wt.exists():
            git(repo_root, "worktree", "remove", "--force", str(wt))
        branch = f"workrig/{run_id}-{sub['subtask_id']}"
        git(repo_root, "branch", "-D", branch)
    merged_wt = repo_root / ".worktrees" / f"{run_id}-merged"
    if merged_wt.exists():
        git(repo_root, "worktree", "remove", "--force", str(merged_wt))
    git(repo_root, "branch", "-D", f"workrig/{run_id}-merged")
    git(repo_root, "worktree", "prune")
    pre_ref = run["pre_ref"]
    sha = git(repo_root, "rev-parse", "--verify", pre_ref).stdout.strip()
    if sha:
        git(repo_root, "reset", "--hard", sha)
        git(repo_root, "clean", "-fd", "-e", ".workrig", "-e", ".worktrees")
    git(repo_root, "update-ref", "-d", pre_ref)
    update_run(
        repo_root, run_id, status="ROLLED_BACK", next_decision="Rolled back cleanly."
    )
    return {"run_id": run_id, "restored_sha": sha, "killed_pgid": killed}


def _line_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:4]


def format_hashlines(path: Path, start: int = 1, end: int | None = None) -> str:
    """Render file lines as `LINE:HASH| content` with `[PATH#TAG]` header."""
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    lo = max(1, start)
    hi = min(len(lines), end or len(lines))
    tag = hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:6]
    body = [f"[{path.name}#{tag}]"]
    body.extend(
        f"{i}:{_line_hash(lines[i - 1])}| {lines[i - 1]}" for i in range(lo, hi + 1)
    )
    return "\n".join(body)


def apply_hashline_edit(
    wt_dir: Path, rel: str, line_no: int, expected_hash: str, new_line: str
) -> tuple[bool, str]:
    """Order-invariant anchored line edit with stale-anchor rejection and .py syntax auto-rollback."""
    root = wt_dir.resolve()
    p = (root / rel).resolve()
    if p != root and root not in p.parents:
        return False, f"PATH_DENIED: {rel}"
    if not p.is_file():
        return False, f"FILE_NOT_FOUND: {rel}"
    raw = p.read_text(encoding="utf-8", errors="ignore")
    lines = raw.splitlines()
    if line_no < 1 or line_no > len(lines):
        return False, f"LINE_OUT_OF_RANGE: {line_no}"
    actual = _line_hash(lines[line_no - 1])
    if actual != expected_hash:
        return (
            False,
            f"STALE_ANCHOR: line {line_no} expected={expected_hash} actual={actual}",
        )
    lines[line_no - 1] = new_line
    updated = "\n".join(lines) + ("\n" if raw.endswith("\n") else "")
    if p.suffix == ".py":
        try:
            compile(updated, str(p), "exec")
        except SyntaxError as exc:
            return False, f"SYNTAX_AUTO_ROLLBACK: {exc}"
    p.write_text(updated, encoding="utf-8")
    return True, f"hashline({rel}:{line_no}): ok"
