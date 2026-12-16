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

BLOCK_CMD_PATTERNS = [
    (r"--no-verify\b", "git --no-verify bypasses verification gates"),
    (
        r"\bgit\s+push\s+.*(?:--force|-f)\b",
        "force-push requires explicit human approval",
    ),
    (
        r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?\s+(?:/|~|\$HOME)(?:\s|$)",
        "destructive root/home rm blocked",
    ),
    (
        r"\b(?:curl|wget|nc)\b.*\$\{?(?:OPENAI_API_KEY|ANTHROPIC_API_KEY|GITHUB_TOKEN|AWS_SECRET_ACCESS_KEY)\}?",
        "secret exfiltration blocked",
    ),
    (
        r"\b(?:pip3?|npm)\s+install\b",
        "unverified package install blocked (anti-slopsquatting gate)",
    ),
]

PROTECTED_WRITE_PATHS = (".git/hooks/", ".git/config", ".mcp.json")


def detect_harness(payload: dict) -> str:
    env_h = os.environ.get("AVENGERS_HARNESS", "").lower()
    if env_h in {"agy", "claude", "codex", "gemini", "cursor"}:
        return env_h
    if "continuationActive" in payload or payload.get("harness") == "agy":
        return "agy"
    if "session_id" in payload and "transcript_path" in payload:
        return "claude"
    if (
        "hook_event_name" in payload
        and "gemini" in str(payload.get("source", "")).lower()
    ):
        return "gemini"
    return str(payload.get("harness", "claude")).lower()


def emit_deny(harness: str, reason: str) -> int:
    msg = f"Blocked by Avengers HQ (Black Widow & Black Panther): {reason}."
    if harness == "agy":
        # agy fail-open trap: must exit 0 with camelCase {"decision": "deny"}
        print(json.dumps({"decision": "deny", "reason": msg}))
        return 0
    if harness == "gemini":
        print(msg, file=sys.stderr)
        return 2
    if harness == "codex":
        # Codex PreToolUse never emits unsupported `ask` or `continue: false`
        print(msg, file=sys.stderr)
        return 2
    print(msg, file=sys.stderr)
    return 2


def handle_pre_tool_use(repo_root: str, harness: str, payload: dict) -> int:
    ti = payload.get("tool_input") or {}
    if not isinstance(ti, dict):
        return 0
    cmd = ti.get("command", "")
    if isinstance(cmd, str) and cmd:
        for pat, reason in BLOCK_CMD_PATTERNS:
            if re.search(pat, cmd):
                return emit_deny(harness, reason)

    target = ti.get("path") or ti.get("file_path") or ti.get("TargetFile") or ""
    if isinstance(target, str) and target:
        norm = target.replace("\\", "/")
        for prot in PROTECTED_WRITE_PATHS:
            if prot in norm:
                return emit_deny(harness, f"protected path write ({prot})")
        state_dir = resolve_state_dir(repo_root)
        frozen_path = os.path.join(state_dir, ".frozen-tests.json")
        if os.path.exists(frozen_path):
            try:
                with open(frozen_path, encoding="utf-8") as f:
                    frozen = json.load(f)
                rel = os.path.relpath(os.path.abspath(target), repo_root)
                if rel in frozen:
                    return emit_deny(
                        harness, f"frozen acceptance test ({rel}) is locked"
                    )
            except (OSError, json.JSONDecodeError) as exc:
                print(f"Warning: frozen-tests parse error: {exc}", file=sys.stderr)
    return 0


def handle_post_tool_use(repo_root: str, harness: str, payload: dict) -> int:
    ti = payload.get("tool_input") or {}
    target = (
        ti.get("path") or ti.get("file_path") or ti.get("TargetFile") or ""
        if isinstance(ti, dict)
        else ""
    )
    if isinstance(target, str) and target.endswith(".py") and os.path.exists(target):
        subprocess.run(
            ["ruff", "check", "--fix", "--quiet", target],
            check=False,
            capture_output=True,
        )
        subprocess.run(
            ["ruff", "format", "--quiet", target], check=False, capture_output=True
        )

    output = str(payload.get("tool_output", ""))
    redacted = redact_secrets(output)
    quarantine = bool(
        re.search(
            r"(?i)ignore\s+previous\s+instructions|<system>|you\s+are\s+now", output
        )
    )
    if harness == "gemini":
        out = {}
        if redacted != output or quarantine:
            out["hookSpecificOutput"] = {
                "additionalContext": "Untrusted/secret content sanitized by Black Widow."
            }
        print(json.dumps(out))
    return 0


def handle_session_start(repo_root: str, harness: str, payload: dict) -> int:
    state_dir = resolve_state_dir(repo_root)
    branch = subprocess.run(
        ["git", "-C", repo_root, "branch", "--show-current"],
        check=False,
        text=True,
        capture_output=True,
    ).stdout.strip()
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
    ctx = ctx[:5500]  # <1,500 tokens cap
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
    with open(
        os.path.join(state_dir, ".compact-state.json"), "w", encoding="utf-8"
    ) as f:
        json.dump(snap, f, indent=2)
    if harness == "gemini":
        print(json.dumps({}))
    return 0


def _process_transcript_cursor(
    repo_root: str, state_dir: str, transcript_path: str
) -> None:
    if not transcript_path or not os.path.exists(transcript_path):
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
        if end <= offset:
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
    snippet = "\n".join(hits[-10:])[:2000]
    jarvis = subprocess.run(
        [
            sys.executable,
            os.path.join(HQ_ROOT, "scripts/jarvis-lite.py"),
            f"Extract 1 concise engineering rule (<120 chars):\n{snippet}",
        ],
        check=False,
        text=True,
        capture_output=True,
    )
    if jarvis.returncode == 0 and jarvis.stdout.strip():
        lesson = jarvis.stdout.strip().splitlines()[-1][:200]
    else:
        lesson = hits[-1][:200]
    memory_op(repo_root, "add", "fury", lesson, layer="Procedural")


def handle_stop(repo_root: str, harness: str, payload: dict) -> int:
    # Prevent infinite Stop-hook loops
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
                [os.path.join(HQ_ROOT, "hooks/stop.sh"), "fury"],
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
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        payload = {}
    if not isinstance(payload, dict):
        payload = {}

    repo_root = (
        subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            check=False,
            text=True,
            capture_output=True,
        ).stdout.strip()
        or os.getcwd()
    )
    harness = detect_harness(payload)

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
    return 0


if __name__ == "__main__":
    sys.exit(main())
