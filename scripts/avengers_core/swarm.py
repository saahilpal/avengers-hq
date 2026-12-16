"""Parallel worktree swarm: spawn, stream-level circuit breaker, merge queue, and reap."""

import json
import os
import select
import shlex
import shutil
import signal
import subprocess
import time

from .contracts import ToolResult, resolve_state_dir
from .security_verify import cmd_verify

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
    with open(_leases_path(repo_root), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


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
    if proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        proc.terminate()
        return
    deadline = time.time() + 5.0
    while time.time() < deadline:
        if proc.poll() is not None:
            return
        time.sleep(0.1)
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        proc.kill()


def spawn_worker(
    repo_root: str, task_id: str, cmd_str: str, timeout_s: int = 120
) -> ToolResult:
    wt_dir = os.path.join(repo_root, ".worktrees", task_id)
    branch = f"swarm/{task_id}"
    if not os.path.exists(wt_dir):
        r = subprocess.run(
            ["git", "-C", repo_root, "worktree", "add", "-b", branch, wt_dir],
            check=False,
            text=True,
            capture_output=True,
        )
        if r.returncode != 0:
            return ToolResult(
                ok=False, error_code="WORKTREE_FAILED", data=r.stderr.strip()
            )
    _copy_worktreeinclude(repo_root, wt_dir)

    leases = _load_leases(repo_root)
    used_ports = {w.get("port", 0) for w in leases["workers"].values()}
    port = 8100
    while port in used_ports:
        port += 1
    env = os.environ.copy()
    env["PORT"] = str(port)

    proc = subprocess.Popen(
        shlex.split(cmd_str),
        cwd=wt_dir,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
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
    lines_out = []
    killed_reason = None

    while True:
        if time.time() - t0 > timeout_s:
            killed_reason = "WALL_TIMEOUT"
            _kill_pg(proc)
            break
        if proc.stdout:
            ready, _, _ = select.select([proc.stdout], [], [], 0.2)
            if not ready:
                if proc.poll() is not None:
                    break
                continue
            line = proc.stdout.readline()
        else:
            line = ""
        if not line:
            if proc.poll() is not None:
                break
            continue
        lines_out.append(line.rstrip())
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

    rc = proc.wait()
    if proc.stdout:
        proc.stdout.close()
    leases["workers"][task_id]["status"] = (
        "failed" if (killed_reason or rc != 0) else "done"
    )
    _save_leases(repo_root, leases)
    if killed_reason:
        return ToolResult(
            ok=False,
            error_code=killed_reason,
            retryable=True,
            data={"task_id": task_id, "port": port, "output": lines_out[-10:]},
        )
    return ToolResult(
        ok=rc == 0,
        error_code=None if rc == 0 else f"EXIT_{rc}",
        data={
            "task_id": task_id,
            "branch": branch,
            "port": port,
            "output": lines_out[-10:],
        },
    )


def merge_worker(repo_root: str, task_id: str) -> ToolResult:
    branch = f"swarm/{task_id}"
    r = subprocess.run(
        ["git", "-C", repo_root, "merge", "--no-commit", "--no-ff", branch],
        check=False,
        text=True,
        capture_output=True,
    )
    if r.returncode != 0:
        subprocess.run(
            ["git", "-C", repo_root, "merge", "--abort"],
            check=False,
            capture_output=True,
        )
        return ToolResult(
            ok=False,
            error_code="MERGE_CONFLICT",
            retryable=False,
            data=r.stdout + r.stderr,
        )
    c = subprocess.run(
        ["git", "-C", repo_root, "commit", "-m", f"Merge {branch}"],
        check=False,
        text=True,
        capture_output=True,
    )
    return ToolResult(
        ok=c.returncode == 0,
        error_code=None if c.returncode == 0 else "COMMIT_FAILED",
        data=c.stdout.strip(),
    )


def reap_workers(repo_root: str) -> ToolResult:
    leases = _load_leases(repo_root)
    reaped = []
    for tid, info in list(leases["workers"].items()):
        pid = info.get("pid")
        alive = False
        if pid:
            try:
                os.kill(pid, 0)
                alive = True
            except (ProcessLookupError, PermissionError):
                alive = False
        if not alive and info.get("status") in {"running", "failed"}:
            info["retries"] = info.get("retries", 0) + 1
            if info["retries"] > 2:
                wt_dir = info.get("worktree")
                if wt_dir and os.path.isdir(wt_dir):
                    shutil.rmtree(wt_dir, ignore_errors=True)
                leases["dead_letter"][tid] = info
                del leases["workers"][tid]
                reaped.append({"task_id": tid, "action": "dead_letter"})
            else:
                info["status"] = "retry_ready"
                reaped.append({"task_id": tid, "action": "retry_ready"})
    _save_leases(repo_root, leases)
    subprocess.run(
        ["git", "-C", repo_root, "worktree", "prune"], check=False, capture_output=True
    )
    return ToolResult(ok=True, data={"reaped": reaped})


def tier3_gate(
    repo_root: str,
    hq_root: str,
    task_id: str,
    impl_cmd: str,
    checker_cmd: str | None = None,
) -> ToolResult:
    """Tier 3 Evaluator-Optimizer + Assurance Gate: Implementer -> fresh Assurance -> Merge."""
    impl = spawn_worker(repo_root, task_id, impl_cmd)
    if not impl.ok:
        return impl
    wt_dir = os.path.join(repo_root, ".worktrees", task_id)
    if checker_cmd:
        chk = subprocess.run(
            shlex.split(checker_cmd),
            cwd=wt_dir,
            check=False,
            text=True,
            capture_output=True,
        )
        if chk.returncode != 0:
            return ToolResult(
                ok=False, error_code="ASSURANCE_VETO", data=chk.stdout + chk.stderr
            )
    else:
        chk = cmd_verify(wt_dir, hq_root)
        if not chk.ok:
            return ToolResult(ok=False, error_code="ASSURANCE_VETO", data=chk.data)
    return merge_worker(repo_root, task_id)
