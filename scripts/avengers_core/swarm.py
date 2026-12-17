"""Parallel worktree swarm: contract-validated spawn, flock leases, loop breakers, merge queue, and reap."""

import fcntl
import json
import os
import re
import select
import shlex
import shutil
import signal
import subprocess
import time
from collections import deque

from .contracts import (
    ToolResult,
    resolve_state_dir,
    validate_assignment,
    verify_payload,
)
from .quarantine import safe_git_cmd

HARNESS_PRESETS = {
    "codex": "codex exec --sandbox workspace-write --json {prompt}",
    "agy": "agy -p {prompt} --output-format stream-json",
    "claude": "claude -p {prompt} --output-format stream-json",
    "gemini": "gemini -p {prompt} --output-format stream-json",
}


def build_harness_cmd(harness: str, prompt: str) -> str:
    tmpl = HARNESS_PRESETS.get(harness)
    if not tmpl:
        raise ValueError(f"Unknown harness preset: {harness}")
    return tmpl.format(prompt=shlex.quote(prompt))


def _leases_path(repo_root: str) -> str:
    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    return os.path.join(state_dir, ".swarm-leases.json")


def _leases_lock_path(repo_root: str) -> str:
    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    return os.path.join(state_dir, ".swarm-leases.lock")


def _load_leases(repo_root: str) -> dict:
    p = _leases_path(repo_root)
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            return {"workers": {}, "dead_letter": {}}
    return {"workers": {}, "dead_letter": {}}


def _save_leases(repo_root: str, data: dict) -> None:
    p = _leases_path(repo_root)
    tmp = f"{p}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def _copy_worktreeinclude(repo_root: str, wt_path: str) -> None:
    inc = os.path.join(repo_root, ".worktreeinclude")
    if not os.path.exists(inc):
        return
    with open(inc, encoding="utf-8") as f:
        for line in f:
            rel = line.strip()
            if not rel or rel.startswith("#"):
                continue
            src = os.path.join(repo_root, rel)
            dst = os.path.join(wt_path, rel)
            if os.path.isfile(src):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)


def _kill_pg(proc: subprocess.Popen) -> None:
    try:
        pgid = os.getpgid(proc.pid)
        os.killpg(pgid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        if proc.poll() is None:
            proc.terminate()
        return
    deadline = time.time() + 5.0
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        time.sleep(0.1)
    try:
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        if proc.poll() is None:
            proc.kill()


def spawn_worker(
    repo_root: str,
    task_id: str,
    cmd_str: str,
    timeout_s: int = 120,
    assignment: dict | None = None,
    require_contract: bool = False,
) -> ToolResult:
    if not re.match(r"^[A-Za-z0-9._-]+$", task_id):
        return ToolResult(ok=False, error_code="INVALID_TASK_ID", data=task_id)
    if require_contract or assignment is not None:
        ok_c, errs = validate_assignment(assignment or {})
        if not ok_c:
            return ToolResult(
                ok=False,
                error_code="CONTRACT_VALIDATION_FAILED",
                data={
                    "errors": errs,
                    "hint": "Provide goal, why, context, owned_files, tools, skills, limits, done_check, report_to, cmd.",
                },
            )

    wt_lock = os.path.join(resolve_state_dir(repo_root), ".worktree.lock")
    os.makedirs(os.path.dirname(wt_lock), exist_ok=True)
    wt_dir = os.path.join(repo_root, ".worktrees", task_id)
    branch = f"swarm/{task_id}"
    with open(wt_lock, "a+", encoding="utf-8") as wlf:
        fcntl.flock(wlf, fcntl.LOCK_EX)
        safe_git_cmd(repo_root, "worktree", "prune")
        if not os.path.exists(wt_dir):
            r = safe_git_cmd(repo_root, "worktree", "add", "-B", branch, wt_dir, "HEAD")
            if r.returncode != 0:
                return ToolResult(
                    ok=False, error_code="WORKTREE_FAILED", data=r.stderr.strip()
                )
    _copy_worktreeinclude(repo_root, wt_dir)

    try:
        cmd_parts = shlex.split(cmd_str)
    except ValueError as exc:
        return ToolResult(ok=False, error_code="SPAWN_FAILED", data=str(exc))
    if not cmd_parts:
        return ToolResult(ok=False, error_code="SPAWN_FAILED", data="Empty command")

    with open(_leases_lock_path(repo_root), "a+", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        leases = _load_leases(repo_root)
        used_ports = {w.get("port", 0) for w in leases["workers"].values()}
        port = 8100
        while port in used_ports:
            port += 1
        env = os.environ.copy()
        env["PORT"] = str(port)

        try:
            proc = subprocess.Popen(
                cmd_parts,
                cwd=wt_dir,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=False,
                start_new_session=True,
            )
        except OSError as exc:
            return ToolResult(ok=False, error_code="SPAWN_FAILED", data=str(exc))
        leases["workers"][task_id] = {
            "pid": proc.pid,
            "branch": branch,
            "worktree": wt_dir,
            "port": port,
            "retries": 0,
            "status": "running",
        }
        _save_leases(repo_root, leases)

    last_calls: list[tuple[str, str]] = []
    last_errors: list[str] = []
    t0 = time.time()
    lines_out: deque[str] = deque(maxlen=200)
    killed_reason = None
    buf = b""
    fd = proc.stdout.fileno() if proc.stdout else None

    while True:
        if time.time() - t0 > timeout_s:
            killed_reason = "WALL_TIMEOUT"
            _kill_pg(proc)
            break
        if fd is not None:
            ready, _, _ = select.select([fd], [], [], 0.2)
            if not ready:
                if proc.poll() is not None:
                    break
                continue
            chunk = os.read(fd, 4096)
        else:
            chunk = b""
        if not chunk:
            if buf:
                lines_out.append(buf.decode("utf-8", errors="replace").rstrip())
                buf = b""
            if proc.poll() is not None:
                break
            continue
        buf += chunk
        while b"\n" in buf:
            raw_line, buf = buf.split(b"\n", 1)
            line = raw_line.decode("utf-8", errors="replace").rstrip()
            lines_out.append(line)
            try:
                evt = json.loads(line)
                if isinstance(evt, dict):
                    if "tool" in evt:
                        sig = (
                            str(evt.get("tool")),
                            json.dumps(evt.get("args", {}), sort_keys=True),
                        )
                        last_calls.append(sig)
                        if len(last_calls) >= 4 and len(set(last_calls[-4:])) == 1:
                            killed_reason = "LOOP_BREAKER_IDENTICAL_CALLS"
                            _kill_pg(proc)
                            break
                    if evt.get("error"):
                        last_errors.append(str(evt["error"]))
                        if len(last_errors) >= 3 and len(set(last_errors[-3:])) == 1:
                            killed_reason = "LOOP_BREAKER_IDENTICAL_ERRORS"
                            _kill_pg(proc)
                            break
            except json.JSONDecodeError:
                pass
        if killed_reason:
            break

    rc = proc.wait()
    if proc.stdout:
        proc.stdout.close()
    out_list = list(lines_out)[-10:]
    with open(_leases_lock_path(repo_root), "w", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        leases = _load_leases(repo_root)
        if task_id in leases["workers"]:
            leases["workers"][task_id]["status"] = (
                "failed" if (killed_reason or rc != 0) else "done"
            )
            _save_leases(repo_root, leases)
    if killed_reason:
        return ToolResult(
            ok=False,
            error_code=killed_reason,
            retryable=True,
            data={"task_id": task_id, "port": port, "output": out_list},
        )
    return ToolResult(
        ok=rc == 0,
        error_code=None if rc == 0 else f"EXIT_{rc}",
        data={
            "task_id": task_id,
            "branch": branch,
            "port": port,
            "output": out_list,
        },
    )


def merge_worker(
    repo_root: str,
    task_id: str,
    require_review: bool = False,
    allow_noop: bool = True,
) -> ToolResult:
    branch = f"swarm/{task_id}"
    branch_sha = safe_git_cmd(repo_root, "rev-parse", branch).stdout.strip()
    if not branch_sha:
        return ToolResult(ok=False, error_code="BRANCH_NOT_FOUND", data=branch)

    if require_review:
        receipt_path = os.path.join(
            resolve_state_dir(repo_root), "reviews", f"{task_id}.json"
        )
        if not os.path.exists(receipt_path):
            return ToolResult(
                ok=False,
                error_code="STAGE_SKIPPED",
                data=f"Missing independent review receipt for {task_id}",
            )
        try:
            with open(receipt_path, encoding="utf-8") as rf:
                receipt = json.load(rf)
        except (OSError, json.JSONDecodeError):
            return ToolResult(
                ok=False, error_code="STAGE_SKIPPED", data="Corrupt review receipt"
            )
        if (
            receipt.get("verdict") != "APPROVE"
            or receipt.get("commit_sha") != branch_sha
            or ("hmac_sha256" in receipt and not verify_payload(receipt))
        ):
            return ToolResult(
                ok=False,
                error_code="ASSURANCE_VETO",
                data=receipt,
            )

    merge_lock = os.path.join(resolve_state_dir(repo_root), ".merge.lock")
    os.makedirs(os.path.dirname(merge_lock), exist_ok=True)
    with open(merge_lock, "w", encoding="utf-8") as mlf:
        fcntl.flock(mlf, fcntl.LOCK_EX)
        ahead = safe_git_cmd(
            repo_root, "rev-list", "--count", f"HEAD..{branch}"
        ).stdout.strip()
        if ahead == "0":
            if not allow_noop:
                return ToolResult(
                    ok=False,
                    error_code="EMPTY_DIFF_FAIL",
                    data=f"Branch {branch} has 0 commits ahead of HEAD.",
                )
            return ToolResult(ok=True, data={"status": "NO_OP", "branch": branch})

        r = safe_git_cmd(repo_root, "merge", "--no-commit", "--no-ff", branch)
        if r.returncode != 0:
            safe_git_cmd(repo_root, "merge", "--abort")
            return ToolResult(
                ok=False,
                error_code="MERGE_CONFLICT",
                retryable=False,
                data=r.stdout + r.stderr,
            )
        c = safe_git_cmd(repo_root, "commit", "-m", f"Merge {branch}")
        return ToolResult(
            ok=c.returncode == 0,
            error_code=None if c.returncode == 0 else "COMMIT_FAILED",
            data=c.stdout.strip() or c.stderr.strip(),
        )


def reap_workers(repo_root: str) -> ToolResult:
    with open(_leases_lock_path(repo_root), "w", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        leases = _load_leases(repo_root)
        reaped = []
        for tid, info in list(leases["workers"].items()):
            pid = info.get("pid")
            alive = False
            if pid and info.get("status") != "failed":
                try:
                    os.kill(pid, 0)
                    alive = True
                except ProcessLookupError:
                    alive = False
                except PermissionError:
                    alive = True
            if not alive and info.get("status") in {"running", "failed"}:
                info["retries"] = info.get("retries", 0) + 1
                if info["retries"] > 2:
                    wt_dir = info.get("worktree")
                    if wt_dir and os.path.isdir(wt_dir):
                        shutil.rmtree(wt_dir, ignore_errors=True)
                    branch = info.get("branch")
                    if branch:
                        safe_git_cmd(repo_root, "branch", "-D", branch)
                    leases["dead_letter"][tid] = info
                    del leases["workers"][tid]
                    reaped.append({"task_id": tid, "action": "dead_letter"})
                else:
                    info["status"] = "retry_ready"
                    reaped.append({"task_id": tid, "action": "retry_ready"})
        _save_leases(repo_root, leases)
    safe_git_cmd(repo_root, "worktree", "prune")
    return ToolResult(ok=True, data={"reaped": reaped})


def tier3_gate(
    repo_root: str,
    hq_root: str,
    task_id: str,
    impl_cmd: str,
    checker_cmd: str | None = None,
    impl_hero: str = "thor",
    reviewer_hero: str = "daredevil",
) -> ToolResult:
    """Tier 3 Evaluator-Optimizer + Independent Fresh-Context Assurance Gate -> Merge."""
    from .review_gate import run_independent_review

    impl = spawn_worker(repo_root, task_id, impl_cmd)
    if not impl.ok:
        return impl
    wt_dir = os.path.join(repo_root, ".worktrees", task_id)
    rev = run_independent_review(
        repo_root,
        hq_root,
        task_id,
        impl_hero=impl_hero,
        reviewer_hero=reviewer_hero,
        target_dir=wt_dir,
        checker_cmd=checker_cmd,
    )
    if not rev.ok:
        return rev
    return merge_worker(repo_root, task_id, require_review=True)
