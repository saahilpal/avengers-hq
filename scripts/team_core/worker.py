"""Lean worker execution: worktree isolation, str_replace, paginated read, allowlisted run_cmd, and CLI/LLM runners."""

import json
import os
import re
import shlex
import shutil
import subprocess
import urllib.error
import urllib.request

from .contracts import ToolResult
from .guards import safe_git_cmd, safe_rel_path, wrap_untrusted_data

ALLOWED_TEST_BINS = {"pytest", "ruff", "npm", "go", "cargo"}


def resolve_runner(prefer_llm: bool = False) -> str | None:
    env_r = os.environ.get("TEAM_RUNNER", "").strip().lower()
    if env_r in {"claude", "codex", "agy", "llm-loop"} and (
        env_r == "llm-loop" or shutil.which(env_r)
    ):
        return env_r
    if prefer_llm:
        return "llm-loop"
    for cli in ("claude", "codex", "agy"):
        if shutil.which(cli):
            return cli
    try:
        with urllib.request.urlopen(
            "http://127.0.0.1:11434/api/tags", timeout=0.5
        ) as r:
            if r.status == 200:
                return "llm-loop"
    except (OSError, urllib.error.URLError):
        pass
    return None


def paginated_read(
    work_dir: str, rel: str, start_line: int = 1, end_line: int | None = None
) -> str:
    full = safe_rel_path(work_dir, rel)
    with open(full, encoding="utf-8", errors="ignore") as f:
        lines = f.read().splitlines()
    if not lines:
        return f"{rel}: [empty]"
    s = max(1, int(start_line))
    e = min(len(lines), int(end_line) if end_line else s + 199, s + 199)
    if s > len(lines) or e < s:
        return f"INVALID_LINE_RANGE: {rel} has {len(lines)} lines"
    body = "\n".join(f"{i}: {lines[i - 1]}" for i in range(s, e + 1))[:8192]
    return f"{rel}:\n{body}\n[lines {s}-{e} of {len(lines)}]"


def apply_str_replace(
    work_dir: str, rel: str, old_str: str, new_str: str
) -> tuple[bool, str]:
    if not old_str:
        return False, "STR_REPLACE_EMPTY_OLD"
    full = safe_rel_path(work_dir, rel)
    if not os.path.isfile(full):
        return False, f"FILE_NOT_FOUND: {rel}"
    with open(full, "rb") as bf:
        raw = bf.read()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    txt = raw.decode("utf-8", errors="ignore").replace("\r\n", "\n")
    old_n, new_n = old_str.replace("\r\n", "\n"), new_str.replace("\r\n", "\n")
    cnt = txt.count(old_n)
    if cnt != 1:
        return False, f"STR_REPLACE_{'NOT_FOUND' if cnt == 0 else 'AMBIGUOUS'} in {rel}"
    out = txt.replace(old_n, new_n, 1)
    if eol == "\r\n":
        out = out.replace("\n", "\r\n")
    with open(full, "w", encoding="utf-8") as f:
        f.write(out)
    return True, f"str_replace({rel}): ok"


def is_safe_test_cmd(cmd_str: str) -> tuple[bool, list[str] | str]:
    if any(c in cmd_str for c in (";", "|", "&", "`", "$", ">", "<", "\n")):
        return False, "Shell metacharacters blocked"
    try:
        parts = shlex.split(cmd_str)
    except ValueError as exc:
        return False, str(exc)
    if not parts:
        return False, "Empty command"
    b = os.path.basename(parts[0])
    if b in {"python", "python3"}:
        if "-m" in parts and parts[parts.index("-m") + 1 : parts.index("-m") + 2] in (
            ["unittest"],
            ["py_compile"],
            ["pytest"],
        ):
            return True, parts
        return False, "python3 only allows -m unittest|py_compile|pytest"
    return (True, parts) if b in ALLOWED_TEST_BINS else (False, f"Blocked binary: {b}")


def _call_local_llm(prompt: str) -> ToolResult:
    body = json.dumps(
        {
            "model": os.environ.get("TEAM_MODEL", "qwen2.5:3b"),
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1200,
            "temperature": 0.1,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:11434/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return ToolResult(
            ok=True, data={"text": data["choices"][0]["message"]["content"]}
        )
    except (
        OSError,
        urllib.error.URLError,
        KeyError,
        IndexError,
        json.JSONDecodeError,
    ) as exc:
        return ToolResult(ok=False, error_code="LLM_FAILED", data=str(exc))


def run_worker_in_worktree(
    repo_root: str,
    task_id: str,
    prompt_goal: str,
    max_steps: int = 6,
    runner: str = "llm-loop",
    cmd_override: str | None = None,
    skills_context: str = "",
) -> ToolResult:
    wt_dir = os.path.join(repo_root, ".worktrees", task_id)
    branch = f"work/{task_id}"
    safe_git_cmd(repo_root, "worktree", "prune")
    if os.path.exists(wt_dir):
        safe_git_cmd(repo_root, "worktree", "remove", "--force", wt_dir)
    r = safe_git_cmd(repo_root, "worktree", "add", "-B", branch, wt_dir, "HEAD")
    if r.returncode != 0:
        return ToolResult(ok=False, error_code="WORKTREE_FAILED", data=r.stderr.strip())

    if cmd_override:
        p = subprocess.run(
            cmd_override,
            cwd=wt_dir,
            shell=True,
            check=False,
            text=True,
            capture_output=True,
            timeout=60,
            start_new_session=True,
        )
        return ToolResult(
            ok=p.returncode == 0,
            error_code=None if p.returncode == 0 else "CMD_FAILED",
            data={
                "branch": branch,
                "wt_dir": wt_dir,
                "out": (p.stdout + p.stderr)[-400:],
            },
        )

    if runner in {"claude", "codex", "agy"}:
        full_goal = (
            f"{prompt_goal}\n\n{skills_context}" if skills_context else prompt_goal
        )
        cli = (
            [runner, "-p", full_goal]
            if runner != "codex"
            else ["codex", "exec", "--full-auto", full_goal]
        )
        p = subprocess.run(
            cli,
            cwd=wt_dir,
            check=False,
            text=True,
            capture_output=True,
            timeout=180,
            start_new_session=True,
        )
        if p.returncode != 0:
            return ToolResult(
                ok=False, error_code="HARNESS_FAILED", data=(p.stdout + p.stderr)[-400:]
            )
        return ToolResult(ok=True, data={"branch": branch, "wt_dir": wt_dir})

    files = safe_git_cmd(wt_dir, "ls-files").stdout.splitlines()[:20]
    snippets = [
        paginated_read(wt_dir, rel, 1, 80)
        for rel in files[:5]
        if rel.endswith(".py") and os.path.isfile(os.path.join(wt_dir, rel))
    ]
    history: list[str] = []
    changed: list[str] = []
    seen_fps: dict[str, int] = {}

    for step in range(1, max_steps + 1):
        p_txt = (
            f"Goal: {prompt_goal}\nFiles: {files}\n"
            + (
                f"Selected Skills:\n{skills_context}\n"
                if step == 1 and skills_context
                else ""
            )
            + ("\n".join(snippets) + "\n" if step == 1 and snippets else "")
            + ("History:\n" + "\n".join(history[-4:]) + "\n" if history else "")
            + "Respond ONLY with valid JSON. Either:\n"
            + '1) {"edits":[{"path":"app.py","content":"full updated file"},{"path":"test_app.py","content":"full updated test"}]}\n'
            + '2) {"tool":"str_replace","path":"...","old_str":"...","new_str":"..."}\n'
            + '3) {"tool":"create_file","path":"...","content":"..."}\n'
            + '4) {"tool":"run_cmd","cmd":"python3 -B -m unittest"}\n'
            + '5) {"tool":"finish","msg":"..."}'
        )
        res = _call_local_llm(p_txt)
        if not res.ok:
            return res
        m = re.search(r"\{[\s\S]*\}", res.data["text"])
        if not m:
            history.append("Invalid JSON")
            continue
        try:
            act = json.loads(m.group(0))
        except json.JSONDecodeError:
            history.append("JSON parse error")
            continue
        if "edits" in act and isinstance(act["edits"], list):
            for ed in act["edits"]:
                rel = str(ed.get("path", "")).strip()
                full = safe_rel_path(wt_dir, rel)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8") as ef:
                    ef.write(str(ed.get("content", "")))
                changed.append(rel)
            break
        tool = str(act.get("tool", ""))
        fp = f"{tool}:{act.get('path', '')}{act.get('cmd', '')}"
        seen_fps[fp] = seen_fps.get(fp, 0) + 1
        if seen_fps[fp] >= 3:
            return ToolResult(ok=False, error_code="LOOP_DETECTED_3X", data=fp)
        if tool == "str_replace":
            rel_sr = str(act.get("path", ""))
            ok_sr, msg = apply_str_replace(
                wt_dir,
                rel_sr,
                str(act.get("old_str", "")),
                str(act.get("new_str", "")),
            )
            if ok_sr:
                changed.append(rel_sr)
                history.append(msg)
            else:
                try:
                    history.append(
                        f"{msg}\nCurrent file:\n{paginated_read(wt_dir, rel_sr, 1, 60)}"
                    )
                except (OSError, ValueError):
                    history.append(msg)
        elif tool == "create_file":
            rel = str(act.get("path", ""))
            full = safe_rel_path(wt_dir, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as cf:
                cf.write(str(act.get("content", "")))
            changed.append(rel)
            history.append(f"created {rel}")
        elif tool == "run_cmd":
            ok_c, parsed = is_safe_test_cmd(str(act.get("cmd", "")))
            if not ok_c:
                history.append(str(parsed))
                continue
            pr = subprocess.run(
                parsed,
                cwd=wt_dir,
                check=False,
                text=True,
                capture_output=True,
                timeout=30,
            )
            history.append(
                wrap_untrusted_data("cmd", (pr.stdout + pr.stderr)[-800:])[
                    "wrapped_text"
                ]
            )
        elif tool == "finish":
            break

    if not changed and not safe_git_cmd(wt_dir, "status", "--porcelain").stdout.strip():
        return ToolResult(
            ok=False, error_code="EMPTY_DIFF_FAIL", data="No changes produced"
        )
    safe_git_cmd(
        wt_dir, "add", "--", *sorted(set(changed))
    ) if changed else safe_git_cmd(wt_dir, "add", "-u")
    safe_git_cmd(wt_dir, "commit", "-m", f"work: {prompt_goal[:50]}")
    return ToolResult(
        ok=True,
        data={"branch": branch, "wt_dir": wt_dir, "files": sorted(set(changed))},
    )
