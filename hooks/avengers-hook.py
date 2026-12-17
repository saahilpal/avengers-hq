#!/usr/bin/env python3
"""Unified cross-harness Python hook engine for Avengers HQ (`PreToolUse`, `PostToolUse`, `SessionStart`, `PreCompact`, `Stop`)."""

import fcntl
import json
import os
import re
import subprocess
import sys

HQ_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HQ_ROOT, "scripts"))

from avengers_core.contracts import redact_secrets, resolve_state_dir
from avengers_core.memory_coala import memory_op
from avengers_core.quarantine import (
    quarantine_untrusted_text,
    safe_git_cmd,
    safe_rel_path,
)

BLOCK_CMD_PATTERNS = [
    (
        r"(?:--no-verify\b|\bgit(?:\s+--?[A-Za-z0-9-]+(?:\s+[^-\s]\S*)?)*\s+commit\b.*(?:\s-n\b|\s-[a-zA-Z]*n[a-zA-Z]*\b))",
        "git --no-verify / -n bypasses verification gates",
    ),
    (
        r"\bgit(?:\s+--?[A-Za-z0-9-]+(?:\s+[^-\s]\S*)?)*\s+push\s+.*(?:--force(?:-with-lease)?|-f\b|\s\+\S+)",
        "force-push requires explicit human approval",
    ),
    (
        r"\brm\s+.*-[a-zA-Z]*r[a-zA-Z]*.*\s+(?:/|~|\$\{?HOME\}?)(?:\s|$)",
        "destructive root/home rm blocked",
    ),
    (
        r"\b(?:curl|wget|nc)\b.*\$\{?(?:OPENAI_API_KEY|ANTHROPIC_API_KEY|GITHUB_TOKEN|AWS_SECRET_ACCESS_KEY)\}?",
        "secret exfiltration blocked",
    ),
    (
        r"\b(?:pip3?|python3?\s+-m\s+pip|uv\s+pip|npm|pnpm|yarn|bun)\s+(?:install|add)\b|\buv\s+add\b",
        "unverified package install blocked (anti-slopsquatting gate)",
    ),
]

PROTECTED_WRITE_PATHS = (
    ".git/hooks/",
    ".git/config",
    ".mcp.json",
    ".cursor/mcp.json",
    ".vscode/mcp.json",
    ".claude/settings.local.json",
    ".gemini/settings.json",
    ".hq/.frozen-tests.json",
    ".team/.frozen-tests.json",
    "hooks/",
)


def detect_harness(payload: dict) -> str:
    env_h = os.environ.get("AVENGERS_HARNESS", "").lower()
    if env_h in {"agy", "claude", "codex", "gemini", "cursor"}:
        return env_h
    if "session_id" in payload and "transcript_path" in payload:
        return "claude"
    if (
        "hook_event_name" in payload
        and "gemini" in str(payload.get("source", "")).lower()
    ):
        return "gemini"
    if "continuationActive" in payload or payload.get("harness") == "agy":
        return "agy"
    return str(payload.get("harness", "claude")).lower()


def emit_deny(harness: str, reason: str) -> int:
    msg = f"Blocked by Avengers HQ (Black Widow & Black Panther): {reason}."
    if harness == "agy":
        print(json.dumps({"decision": "deny", "reason": msg}))
        return 0
    print(msg, file=sys.stderr)
    return 2


def handle_pre_tool_use(repo_root: str, harness: str, payload: dict) -> int:
    ti = payload.get("tool_input")
    if not isinstance(ti, dict):
        return emit_deny(harness, "missing or non-dict tool_input (fail-closed)")
    cmd = ti.get("command", "")
    if isinstance(cmd, str) and cmd:
        for pat, reason in BLOCK_CMD_PATTERNS:
            if re.search(pat, cmd):
                return emit_deny(harness, reason)
        for prot in PROTECTED_WRITE_PATHS:
            p_base = prot.rstrip("/")
            if re.search(
                rf"(?:^|[\s/'\"=]){re.escape(p_base)}(?:$|[\s/'\"])", cmd
            ) and re.search(
                r"(?:>|>>|\bsed\s+-i|\bmv\b|\brm\b|\bcp\b|\btee\b|\bdd\b|\bln\b|\btruncate\b|\bchmod\b|\bgit\s+config\b|\bpython3?\s+-c\b)",
                cmd,
            ):
                return emit_deny(harness, f"shell mutation of protected path ({prot})")

    tool_name = str(payload.get("tool_name") or payload.get("tool") or "").lower()
    is_read_only_tool = tool_name in {
        "read",
        "view_file",
        "grep",
        "glob",
        "grep_search",
        "find_by_name",
        "list_dir",
        "read_file",
    }
    target = (
        ti.get("path")
        or ti.get("file_path")
        or ti.get("TargetFile")
        or ti.get("target_file")
        or ti.get("notebook_path")
        or ti.get("dest")
        or ti.get("destination")
        or ""
    )
    if isinstance(target, str) and target:
        real_root = os.path.realpath(repo_root)
        try:
            abs_t = target if os.path.isabs(target) else os.path.join(real_root, target)
            real_target = safe_rel_path(
                real_root, os.path.relpath(abs_t, real_root), allow_state=True
            )
        except ValueError as exc:
            return emit_deny(harness, str(exc))
        rel_norm = os.path.relpath(real_target, real_root).replace("\\", "/")
        if is_read_only_tool:
            if os.path.basename(rel_norm).startswith(".env") or rel_norm.startswith(
                ".git/"
            ):
                return emit_deny(harness, f"protected secret read ({rel_norm})")
        else:
            for prot in PROTECTED_WRITE_PATHS:
                if rel_norm == prot.rstrip("/") or rel_norm.startswith(prot):
                    return emit_deny(harness, f"protected path write ({prot})")
            state_dir = resolve_state_dir(repo_root)
            frozen_path = os.path.join(state_dir, ".frozen-tests.json")
            if os.path.exists(frozen_path):
                try:
                    with open(frozen_path, encoding="utf-8") as f:
                        raw_frozen = json.load(f)
                    if isinstance(raw_frozen, dict) and "hashes" in raw_frozen:
                        from avengers_core.contracts import verify_payload

                        if not verify_payload(raw_frozen):
                            return emit_deny(
                                harness,
                                "tampered .frozen-tests.json HMAC (fail-closed)",
                            )
                        frozen = raw_frozen["hashes"]
                    else:
                        frozen = raw_frozen
                    frozen_lower = {
                        os.path.normpath(k).replace("\\", "/").lower() for k in frozen
                    }
                    if (
                        os.path.normpath(rel_norm).replace("\\", "/").lower()
                        in frozen_lower
                    ):
                        return emit_deny(
                            harness, f"frozen acceptance test ({rel_norm}) is locked"
                        )
                except (OSError, json.JSONDecodeError):
                    return emit_deny(
                        harness, "corrupt .frozen-tests.json (fail-closed)"
                    )
    return 0


def handle_post_tool_use(repo_root: str, harness: str, payload: dict) -> int:
    ti = payload.get("tool_input") or {}
    target = (
        ti.get("path") or ti.get("file_path") or ti.get("TargetFile") or ""
        if isinstance(ti, dict)
        else ""
    )
    if isinstance(target, str) and target.endswith(".py"):
        try:
            real_target = safe_rel_path(
                repo_root,
                os.path.relpath(
                    os.path.join(repo_root, target)
                    if not os.path.isabs(target)
                    else target,
                    repo_root,
                ),
            )
            if os.path.isfile(real_target):
                subprocess.run(
                    ["ruff", "check", "--fix", "--quiet", "--", real_target],
                    check=False,
                    capture_output=True,
                )
                subprocess.run(
                    ["ruff", "format", "--quiet", "--", real_target],
                    check=False,
                    capture_output=True,
                )
        except (ValueError, FileNotFoundError):
            pass

    output = str(payload.get("tool_output", ""))
    q = quarantine_untrusted_text(output)
    if harness == "gemini":
        out = {}
        if q["secrets_redacted"] or q["injection_detected"]:
            out["hookSpecificOutput"] = {
                "additionalContext": "Untrusted/secret content sanitized by Black Widow."
            }
        print(json.dumps(out))
    elif q["secrets_redacted"] or q["injection_detected"]:
        print(
            "Warning: untrusted/secret content sanitized by Black Widow.",
            file=sys.stderr,
        )
    return 0


def handle_session_start(repo_root: str, harness: str, payload: dict) -> int:
    state_dir = resolve_state_dir(repo_root)
    branch = safe_git_cmd(repo_root, "branch", "--show-current").stdout.strip()
    board_path = os.path.join(state_dir, "board.md")
    active = []
    if os.path.exists(board_path):
        with open(board_path, encoding="utf-8") as f:
            for line in f:
                if (
                    "| `in_progress`" in line
                    or "| `todo`" in line
                    or "| `blocked`" in line
                ):
                    active.append(line.strip())
    compact_note = ""
    compact_path = os.path.join(state_dir, ".compact-state.json")
    if os.path.exists(compact_path) and (
        payload.get("source") == "compact" or payload.get("restore")
    ):
        try:
            with open(compact_path, encoding="utf-8") as cf:
                c = json.load(cf)
            compact_note = f"\nRestored PreCompact: task={c.get('active_task')} files={c.get('touched_files')} questions={c.get('open_questions')}"
        except (OSError, json.JSONDecodeError):
            pass
    ctx = (
        f"Avengers HQ | branch={branch} | active_tasks={len(active)}\n"
        + "\n".join(active[:5])
        + compact_note
    )
    ctx = ctx[:5500]
    if harness == "gemini":
        print(json.dumps({"hookSpecificOutput": {"additionalContext": ctx}}))
    else:
        print(ctx)
    return 0


def handle_pre_compact(repo_root: str, harness: str, payload: dict) -> int:
    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    snap = {
        "active_task": payload.get("active_task", ""),
        "touched_files": payload.get("touched_files", []),
        "open_questions": payload.get("open_questions", []),
    }
    compact_p = os.path.join(state_dir, ".compact-state.json")
    tmp_p = f"{compact_p}.tmp.{os.getpid()}"
    with open(tmp_p, "w", encoding="utf-8") as f:
        json.dump(snap, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_p, compact_p)
    if harness == "gemini":
        print(json.dumps({}))
    return 0


def _process_transcript_cursor(
    repo_root: str, state_dir: str, transcript_path: str
) -> None:
    if (
        not transcript_path
        or os.path.islink(transcript_path)
        or not os.path.isfile(transcript_path)
    ):
        return
    cursors_path = os.path.join(state_dir, ".transcript-cursors.json")
    cursors = {}
    if os.path.exists(cursors_path):
        try:
            with open(cursors_path, encoding="utf-8") as f:
                cursors = json.load(f)
        except (OSError, json.JSONDecodeError):
            cursors = {}
    offset = int(cursors.get(transcript_path, 0))
    with open(transcript_path, "rb") as tf:
        tf.seek(0, os.SEEK_END)
        end = tf.tell()
        if end < offset:
            offset = 0
        if end == offset:
            return
        tf.seek(offset)
        chunk = tf.read().decode("utf-8", errors="ignore")
    cursors[transcript_path] = end
    with open(cursors_path, "w", encoding="utf-8") as cf:
        json.dump(cursors, cf)

    hits = [
        ln.strip()
        for ln in chunk.splitlines()
        if re.search(r"(?i)\b(?:error|fail|fix|rule|lesson)\b", ln)
    ]
    if not hits:
        return
    sanitized_hits = [
        quarantine_untrusted_text(h)["sanitized_text"] for h in hits[-10:]
    ]
    snippet = redact_secrets("\n".join(sanitized_hits))[:2000]
    jarvis = subprocess.run(
        [
            sys.executable,
            os.path.join(HQ_ROOT, "scripts/jarvis-lite.py"),
            "--model",
            "qwen2.5:3b",
            f"Extract 1 concise engineering rule (<120 chars):\n{snippet}",
        ],
        check=False,
        text=True,
        capture_output=True,
        timeout=30,
    )
    if jarvis.returncode == 0 and jarvis.stdout.strip():
        lesson = quarantine_untrusted_text(jarvis.stdout.strip().splitlines()[-1])[
            "sanitized_text"
        ][:200]
    else:
        lesson = sanitized_hits[-1][:200]
    memory_op(repo_root, "add", "cap", lesson, layer="Procedural")


def handle_stop(repo_root: str, harness: str, payload: dict) -> int:
    if (
        payload.get("stop_hook_active")
        or payload.get("continuationActive")
        or int(payload.get("loop_count", 0) or 0) > 0
    ):
        if harness == "gemini":
            print(json.dumps({}))
        return 0

    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    if "--worker" in sys.argv:
        lock_path = os.path.join(state_dir, ".stop.lock")
        with open(lock_path, "w", encoding="utf-8") as lf:
            fcntl.flock(lf, fcntl.LOCK_EX)
            tpath = os.environ.get("AVENGERS_TRANSCRIPT_PATH", "")
            _process_transcript_cursor(repo_root, state_dir, tpath)
            subprocess.run(
                [os.path.join(HQ_ROOT, "hooks/stop.sh"), "cap"],
                cwd=repo_root,
                check=False,
                capture_output=True,
            )
        return 0

    env = os.environ.copy()
    if payload.get("transcript_path"):
        env["AVENGERS_TRANSCRIPT_PATH"] = str(payload["transcript_path"])
    subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "Stop", "--worker"],
        cwd=repo_root,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    if harness == "gemini":
        print(json.dumps({}))
    return 0


def main() -> int:
    event = (
        sys.argv[1]
        if len(sys.argv) > 1 and not sys.argv[1].startswith("-")
        else "SessionStart"
    )
    raw = sys.stdin.read() if not sys.stdin.isatty() else ""
    if not raw.strip():
        if event in ("PreToolUse", "BeforeTool"):
            print(
                "Blocked by Avengers HQ: empty hook payload (fail-closed).",
                file=sys.stderr,
            )
            return 2
        payload = {}
    else:
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            if event in ("PreToolUse", "BeforeTool"):
                print(
                    "Blocked by Avengers HQ: malformed hook JSON (fail-closed).",
                    file=sys.stderr,
                )
                return 2
            payload = {}
    if not isinstance(payload, dict):
        if event in ("PreToolUse", "BeforeTool"):
            print(
                "Blocked by Avengers HQ: non-object hook payload (fail-closed).",
                file=sys.stderr,
            )
            return 2
        payload = {}

    repo_root = (
        safe_git_cmd(os.getcwd(), "rev-parse", "--show-toplevel").stdout.strip()
        or os.getcwd()
    )
    harness = detect_harness(payload)

    try:
        if event in ("PreToolUse", "BeforeTool"):
            return handle_pre_tool_use(repo_root, harness, payload)
        if event in ("PostToolUse", "AfterTool"):
            return handle_post_tool_use(repo_root, harness, payload)
        if event == "SessionStart":
            return handle_session_start(repo_root, harness, payload)
        if event == "PreCompact":
            return handle_pre_compact(repo_root, harness, payload)
        if event in ("Stop", "SessionEnd"):
            return handle_stop(repo_root, harness, payload)
        return emit_deny(harness, f"unknown hook event ({event})")
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        if event in ("PreToolUse", "BeforeTool"):
            return emit_deny(harness, f"hook error ({exc})")
        return 0


if __name__ == "__main__":
    sys.exit(main())
