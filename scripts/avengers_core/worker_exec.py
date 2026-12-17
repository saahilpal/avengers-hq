"""Real-world worker executor: bounded ReAct loop with str_replace, paginated reads, allowlisted run_cmd, and mid-task skill discovery."""

import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from fnmatch import fnmatch

from .contracts import ToolResult
from .llm_wire import chat_completion, probe_secret
from .quarantine import safe_git_cmd, safe_rel_path, wrap_untrusted_data

_ALLOWED_TEST_BINS = {"pytest", "ruff", "npm", "go", "cargo", "swift"}


def _load_wire_config() -> dict:
    p = os.path.expanduser("~/.config/avengers/wire.json")
    if os.path.isfile(p):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            pass
    return {
        "adapter": "openai",
        "base_url": "http://127.0.0.1:11434/v1",
        "model": "qwen2.5:3b",
        "env_key": None,
    }


def _read_capsule(capsule_path: str) -> tuple[str, list[str], int]:
    """Read capsule markdown and extract (text, owned_files, max_steps)."""
    if not capsule_path or not os.path.isfile(capsule_path):
        return "", ["*"], 8
    try:
        with open(capsule_path, encoding="utf-8", errors="ignore") as f:
            text = f.read()[:8000]
    except OSError:
        return "", ["*"], 8

    owned = ["*"]
    m_own = re.search(r"Owned files:\s*(.+)", text)
    if m_own:
        raw = [x.strip() for x in m_own.group(1).split(",") if x.strip()]
        if raw:
            owned = raw

    max_steps = 8
    m_lim = re.search(r"Limits:\s*(\{[^\n]+\})", text)
    if m_lim:
        try:
            lim = json.loads(m_lim.group(1).replace("'", '"'))
            max_steps = max(1, min(20, int(lim.get("max_steps", 8))))
        except (ValueError, json.JSONDecodeError):
            pass
    return text, owned, max_steps


def _is_owned(rel: str, owned_files: list[str]) -> bool:
    if not owned_files:
        return False
    if "*" in owned_files:
        return True
    return any(fnmatch(rel, g) for g in owned_files)


def _extract_json(raw: str) -> dict | None:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        return None


def _is_safe_test_cmd(cmd_str: str) -> tuple[bool, list[str] | str]:
    if any(ch in cmd_str for ch in (";", "|", "&", "`", "$", ">", "<", "\n", "\r")):
        return False, "Shell metacharacters are not allowed in run_cmd"
    try:
        parts = shlex.split(cmd_str)
    except ValueError as exc:
        return False, str(exc)
    if not parts:
        return False, "Empty command"
    b = os.path.basename(parts[0])
    if b in {"python", "python3"}:
        if any(f in parts[1:] for f in ("-c", "-e", "--eval")):
            return False, "Inline python -c/-e is blocked in run_cmd"
        if "-m" in parts:
            idx = parts.index("-m")
            mod = parts[idx + 1] if idx + 1 < len(parts) else ""
            if mod not in {"unittest", "py_compile", "pytest"}:
                return (
                    False,
                    f"Only unittest/py_compile/pytest modules allowed (got {mod})",
                )
            return True, parts
        return False, "python3 must invoke -m unittest|py_compile|pytest"
    if b in _ALLOWED_TEST_BINS:
        return True, parts
    return (
        False,
        f"Command '{b}' not in allowlist ({sorted(_ALLOWED_TEST_BINS | {'python3'})})",
    )


def _sanitized_cmd_env() -> dict[str, str]:
    env = {}
    for k in ("PATH", "HOME", "USER", "LANG", "LC_ALL", "TMPDIR", "PYTHONPATH"):
        if k in os.environ:
            env[k] = os.environ[k]
    return env


def _py_compile_files(work_dir: str, rel_paths: list[str]) -> tuple[bool, str]:
    py_files: list[str] = []
    for p in rel_paths:
        if not p.endswith(".py"):
            continue
        try:
            full = safe_rel_path(work_dir, p, allow_state=False)
            if os.path.isfile(full):
                py_files.append(p)
        except ValueError:
            continue
    if not py_files:
        return True, "no python files to compile"
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "py_compile", *py_files],
        cwd=work_dir,
        check=False,
        text=True,
        capture_output=True,
        timeout=30,
        env=_sanitized_cmd_env(),
    )
    if proc.returncode != 0:
        return False, (proc.stdout + proc.stderr).strip()[:400]
    return True, f"py_compile ok ({len(py_files)} files)"


def _commit_changes(
    work_dir: str, changed_files: list[str], commit_msg: str, require_diff: bool
) -> ToolResult:
    unique_files = sorted(set(changed_files))
    ok_py, py_msg = _py_compile_files(work_dir, unique_files)
    if not ok_py:
        return ToolResult(ok=False, error_code="PY_COMPILE_FAILED", data=py_msg)

    status = safe_git_cmd(work_dir, "status", "--porcelain").stdout.strip()
    if not status:
        if require_diff:
            return ToolResult(
                ok=False,
                error_code="EMPTY_DIFF_FAIL",
                data="Worker produced no changes in worktree.",
            )
        return ToolResult(ok=True, data={"applied": 0, "status": "NO_OP"})

    if unique_files:
        safe_git_cmd(work_dir, "add", "--", *unique_files)
    else:
        safe_git_cmd(work_dir, "add", "-u")
    msg = (commit_msg or "Apply Hero edit").strip()[:72]
    c = safe_git_cmd(work_dir, "commit", "-m", msg)
    if c.returncode != 0:
        return ToolResult(
            ok=False,
            error_code="COMMIT_FAILED",
            data=(c.stdout + c.stderr).strip()[:300],
        )
    return ToolResult(
        ok=True,
        data={"applied": len(unique_files), "files": unique_files},
    )


def _paginated_read(
    work_dir: str, rel: str, start_line: int = 1, end_line: int | None = None
) -> str:
    full = safe_rel_path(work_dir, rel, allow_state=False)
    with open(full, encoding="utf-8", errors="ignore") as f:
        all_lines = f.read().splitlines()
    total = len(all_lines)
    if total == 0:
        return f"read_file({rel}): [empty file, 0 lines]"
    s = max(1, int(start_line))
    e = min(total, int(end_line) if end_line is not None else s + 199)
    e = min(e, s + 199)
    if s > total or e < s:
        return f"INVALID_LINE_RANGE: {rel} has {total} lines (requested {s}..{e})"
    numbered = [f"{idx}: {all_lines[idx - 1]}" for idx in range(s, e + 1)]
    out = "\n".join(numbered)[:8192]
    has_more = e < total
    nxt = e + 1 if has_more else None
    footer = f"\n[lines {s}-{e} of {total} | has_more={str(has_more).lower()} | next_start_line={nxt}]"
    return f"read_file({rel}):\n{out}{footer}"


def _apply_str_replace(
    work_dir: str, rel: str, old_str: str, new_str: str, owned_files: list[str]
) -> tuple[bool, str]:
    if not rel or not _is_owned(rel, owned_files):
        return False, f"OWNED_FILES_VIOLATION: {rel} not in {owned_files}"
    if not old_str:
        return False, "STR_REPLACE_NOT_FOUND: old_str must be non-empty"
    full = safe_rel_path(work_dir, rel, allow_state=False)
    if not os.path.isfile(full):
        return False, f"FILE_NOT_FOUND: {rel}"
    with open(full, "rb") as bf:
        raw_bytes = bf.read()
    eol = "\r\n" if b"\r\n" in raw_bytes else "\n"
    text = raw_bytes.decode("utf-8", errors="ignore").replace("\r\n", "\n")
    old_n = old_str.replace("\r\n", "\n")
    new_n = new_str.replace("\r\n", "\n")
    cnt = text.count(old_n)
    if cnt == 0:
        return (
            False,
            f"STR_REPLACE_NOT_FOUND in {rel}: use read_file to verify exact text/indentation.",
        )
    if cnt > 1:
        return (
            False,
            f"STR_REPLACE_AMBIGUOUS in {rel} ({cnt} matches): include surrounding lines.",
        )
    updated = text.replace(old_n, new_n, 1)
    if eol == "\r\n":
        updated = updated.replace("\n", "\r\n")
    with open(full, "w", encoding="utf-8") as f:
        f.write(updated)
    return True, f"str_replace({rel}): replaced 1 occurrence"


def run_llm_worker(
    work_dir: str,
    capsule_path: str,
    goal: str,
    max_steps: int | None = None,
    require_diff: bool = True,
) -> ToolResult:
    """Run a bounded multi-step ReAct tool loop using str_replace, paginated reads, and live NDJSON telemetry."""
    cfg = _load_wire_config()
    api_key = probe_secret(cfg.get("env_key"))
    capsule_text, owned_files, cap_steps = _read_capsule(capsule_path)
    steps_limit = max_steps or cap_steps
    files = safe_git_cmd(work_dir, "ls-files").stdout.splitlines()[:40]

    seed_snippets = []
    for rel in files[:6]:
        if rel.endswith((".py", ".js", ".ts", ".md")) and os.path.isfile(
            os.path.join(work_dir, rel)
        ):
            try:
                seed_snippets.append(_paginated_read(work_dir, rel, 1, 80))
            except (OSError, ValueError):
                continue

    history: list[str] = []
    changed_files: list[str] = []
    recent_sigs: list[str] = []

    for step in range(1, steps_limit + 1):
        prompt = (
            "You are a coding Hero in an isolated Git worktree. Work step by step using tools.\n"
            f"Goal: {goal}\n"
            f"Owned files globs: {owned_files}\n"
            f"Tracked files: {files}\n"
            + (
                "Initial files:\n" + "\n".join(seed_snippets) + "\n"
                if seed_snippets and step == 1
                else ""
            )
            + (f"Capsule:\n{capsule_text[:3500]}\n" if capsule_text else "")
            + ("History:\n" + "\n".join(history[-6:]) + "\n" if history else "")
            + f"Step {step}/{steps_limit}. Respond ONLY with valid JSON for ONE action:\n"
            '- {"tool": "read_file", "path": "rel/path.py", "start_line": 1, "end_line": 120}\n'
            '- {"tool": "search_files", "pattern": "regex"}\n'
            '- {"tool": "str_replace", "path": "rel/path.py", "old_str": "exact old", "new_str": "new code"}\n'
            '- {"tool": "create_file", "path": "rel/new.py", "content": "full new file"}\n'
            '- {"tool": "run_cmd", "cmd": "python3 -B -m unittest"}\n'
            '- {"tool": "finish", "commit_msg": "short msg"}\n'
        )
        res = chat_completion(
            adapter_kind=cfg.get("adapter", "openai"),
            base_url=cfg.get("base_url", "http://127.0.0.1:11434/v1"),
            model=cfg.get("model", "qwen2.5:3b"),
            api_key=api_key,
            prompt=prompt,
            max_tokens=1600,
            timeout=60,
        )
        if not res.ok:
            return res

        raw = (res.data or {}).get("text", "").strip()
        action = _extract_json(raw)
        if not action:
            history.append(f"Step {step}: invalid JSON output; return one JSON object.")
            continue

        # Direct edits fallback (allowed for new files or small files <120 lines)
        if "edits" in action and isinstance(action.get("edits"), list):
            for ed in action["edits"]:
                rel = str(ed.get("path", "")).strip()
                if not rel or not _is_owned(rel, owned_files):
                    return ToolResult(
                        ok=False,
                        error_code="OWNED_FILES_VIOLATION",
                        data=f"{rel} not in {owned_files}",
                    )
                full = safe_rel_path(work_dir, rel, allow_state=False)
                if os.path.isfile(full):
                    with open(full, encoding="utf-8", errors="ignore") as ef:
                        if len(ef.read().splitlines()) > 120:
                            return ToolResult(
                                ok=False,
                                error_code="WHOLE_FILE_OVERWRITE_BLOCKED",
                                data=f"Use str_replace for files >120 lines ({rel})",
                            )
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8") as f:
                    f.write(str(ed.get("content", "")))
                changed_files.append(rel)
            return _commit_changes(
                work_dir,
                changed_files,
                str(action.get("commit_msg") or "Apply Hero edit"),
                require_diff=require_diff,
            )

        tool = str(action.get("tool", "")).strip()
        sig_hash = hashlib.sha256(
            json.dumps(
                {
                    "tool": tool,
                    "a": str(
                        action.get("path", "")
                        or action.get("cmd", "")
                        or action.get("pattern", "")
                    ),
                },
                sort_keys=True,
            ).encode("utf-8")
        ).hexdigest()[:12]
        print(json.dumps({"step": step, "tool": tool, "args": sig_hash}), flush=True)

        recent_sigs.append(f"{tool}:{sig_hash}")
        if len(recent_sigs) >= 4 and (
            recent_sigs[-1] == recent_sigs[-2] == recent_sigs[-3]
            or (
                recent_sigs[-1] == recent_sigs[-3]
                and recent_sigs[-2] == recent_sigs[-4]
            )
        ):
            return ToolResult(
                ok=False,
                error_code="LOOP_BREAKER_IDENTICAL_CALLS",
                data=f"Sliding-window cycle detected: {recent_sigs[-4:]}",
            )

        if tool == "read_file":
            rel = str(action.get("path", "")).strip()
            try:
                history.append(
                    _paginated_read(
                        work_dir,
                        rel,
                        int(action.get("start_line", 1)),
                        action.get("end_line"),
                    )
                )
            except (OSError, ValueError) as exc:
                history.append(f"read_file({rel}) error: {exc}")
        elif tool == "search_files":
            pat = str(action.get("pattern", "")).strip()
            hits: list[str] = []
            try:
                rx = re.compile(pat)
                for rel in files:
                    full = safe_rel_path(work_dir, rel, allow_state=False)
                    if not os.path.isfile(full) or os.path.islink(full):
                        continue
                    with open(full, encoding="utf-8", errors="ignore") as f:
                        for idx, line in enumerate(f, 1):
                            if rx.search(line):
                                hits.append(f"{rel}:{idx}: {line.rstrip()[:120]}")
                                if len(hits) >= 20:
                                    break
                    if len(hits) >= 20:
                        break
            except (re.error, ValueError) as exc:
                hits.append(f"search error: {exc}")
            history.append(
                f"search_files({pat}):\n" + ("\n".join(hits) or "no matches")
            )
        elif tool == "str_replace":
            rel = str(action.get("path", "")).strip()
            ok_sr, msg_sr = _apply_str_replace(
                work_dir,
                rel,
                str(action.get("old_str", "")),
                str(action.get("new_str", "")),
                owned_files,
            )
            if ok_sr:
                changed_files.append(rel)
            history.append(msg_sr)
        elif tool in {"create_file", "patch_file"}:
            rel = str(action.get("path", "")).strip()
            if not rel or not _is_owned(rel, owned_files):
                history.append(
                    f"{tool}({rel}) denied: outside owned_files {owned_files}"
                )
                continue
            try:
                full = safe_rel_path(work_dir, rel, allow_state=False)
                if os.path.isfile(full):
                    with open(full, encoding="utf-8", errors="ignore") as ef:
                        if len(ef.read().splitlines()) > 120:
                            history.append(
                                f"{tool}({rel}) denied: use str_replace for existing files >120 lines."
                            )
                            continue
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8") as f:
                    f.write(str(action.get("content", "")))
                changed_files.append(rel)
                history.append(
                    f"{tool}({rel}): wrote {len(str(action.get('content', '')))} bytes"
                )
            except (OSError, ValueError) as exc:
                history.append(f"{tool}({rel}) error: {exc}")
        elif tool == "run_cmd":
            cmd_str = str(action.get("cmd", "")).strip()
            ok_cmd, parsed_cmd = _is_safe_test_cmd(cmd_str)
            if not ok_cmd:
                history.append(f"run_cmd denied: {parsed_cmd}")
                continue
            try:
                proc = subprocess.run(
                    parsed_cmd,
                    cwd=work_dir,
                    check=False,
                    text=True,
                    capture_output=True,
                    timeout=30,
                    env=_sanitized_cmd_env(),
                    start_new_session=True,
                )
                wrapped = wrap_untrusted_data(
                    "cmd_output", (proc.stdout + proc.stderr).strip()[:1200]
                )
                history.append(
                    f"run_cmd({cmd_str}) rc={proc.returncode}:\n{wrapped['wrapped_text']}"
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                history.append(f"run_cmd({cmd_str}) error: {exc}")
        elif tool == "finish":
            return _commit_changes(
                work_dir,
                changed_files,
                str(action.get("commit_msg") or "Apply Hero edit"),
                require_diff=require_diff,
            )
        else:
            history.append(
                f"Unknown tool '{tool}'. Use read_file, search_files, str_replace, create_file, run_cmd, or finish."
            )

    if not require_diff:
        return ToolResult(ok=True, data={"applied": 0, "status": "NO_OP"})
    return ToolResult(
        ok=False,
        error_code="EMPTY_DIFF_FAIL",
        data=f"Reached max_steps={steps_limit} without calling finish.",
    )


def run_harness_worker(
    runner: str,
    work_dir: str,
    capsule_path: str,
    goal: str,
    require_diff: bool = True,
) -> ToolResult:
    """Invoke a real external CLI harness (codex/claude/gemini/agy) inside work_dir."""
    capsule_text, _, _ = _read_capsule(capsule_path)
    prompt = f"Goal: {goal}\n\n{capsule_text[:3500]}" if capsule_text else goal
    if runner == "codex":
        cmd = ["codex", "exec", "--full-auto", prompt]
    elif runner == "claude":
        cmd = ["claude", "-p", prompt]
    elif runner == "gemini":
        cmd = ["gemini", "-p", prompt]
    elif runner == "agy":
        cmd = ["agy", "-p", "--dangerously-skip-permissions", prompt]
    else:
        return ToolResult(ok=False, error_code="UNKNOWN_RUNNER", data=runner)

    try:
        proc = subprocess.run(
            cmd,
            cwd=work_dir,
            check=False,
            text=True,
            capture_output=True,
            timeout=180,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return ToolResult(ok=False, error_code="RUNNER_FAILED", data=str(exc))

    if proc.returncode != 0:
        return ToolResult(
            ok=False,
            error_code="RUNNER_FAILED",
            data=(proc.stdout + proc.stderr).strip()[:400],
        )

    status = safe_git_cmd(work_dir, "status", "--porcelain").stdout.strip()
    if status:
        changed = [
            ln[3:].strip().split(" -> ")[-1]
            for ln in status.splitlines()
            if len(ln) > 3
        ]
        return _commit_changes(
            work_dir, changed, f"{runner}: {goal[:50]}", require_diff=require_diff
        )

    ahead = safe_git_cmd(work_dir, "rev-list", "--count", "HEAD~1..HEAD").stdout.strip()
    if require_diff and ahead == "0":
        return ToolResult(
            ok=False,
            error_code="EMPTY_DIFF_FAIL",
            data="Harness produced no commit or diff.",
        )
    return ToolResult(ok=True, data={"runner": runner, "capsule": capsule_path})


def main() -> int:
    if len(sys.argv) < 4:
        print(
            "Usage: worker_exec.py <work_dir> <capsule_path> <goal> [runner] [--allow-noop]",
            file=sys.stderr,
        )
        return 1
    args = [a for a in sys.argv[1:] if a != "--allow-noop"]
    require_diff = "--allow-noop" not in sys.argv[1:]
    runner = args[3] if len(args) > 3 else "llm-loop"
    if runner == "llm-loop":
        res = run_llm_worker(args[0], args[1], args[2], require_diff=require_diff)
    else:
        res = run_harness_worker(
            runner, args[0], args[1], args[2], require_diff=require_diff
        )
    print(res.to_json())
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())
