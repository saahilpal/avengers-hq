#!/usr/bin/env python3
"""Fail-closed safety hook for Claude Code, Codex CLI (.codex/hooks.json), and Antigravity (.agents/hooks.json)."""

import json
import os
import re
import sys

TEAM_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(TEAM_ROOT, "scripts"))

from team_core.contracts import resolve_state_dir
from team_core.guards import safe_git_cmd, safe_rel_path

BLOCK_CMDS = (
    (r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?\s+(/|\~|\.\.)", "destructive recursive delete"),
    (r"\bgit\s+push\b[^\n]*(?:--force|-f)\b", "force-push blocked"),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard blocked"),
    (r"--no-verify\b", "hook bypass (--no-verify) blocked"),
    (r"\bpip3?\s+install\b(?!.*==)", "unpinned pip install blocked (Row 24)"),
    (r"\b(?:curl|wget)\b[^\n]*\|\s*(?:sh|bash)\b", "remote pipe-to-shell blocked"),
)
PROTECTED = (".git/", ".team_state/", ".claude/", ".codex/", ".agents/", "hooks/")
READ_TOOLS = {
    "read",
    "view_file",
    "read_file",
    "grep",
    "glob",
    "grep_search",
    "find_by_name",
}


def _detect_harness(payload: dict) -> str:
    env_h = os.environ.get("TEAM_HARNESS", "").lower()
    if env_h in {"agy", "claude", "codex"}:
        return env_h
    if "toolCall" in payload or "tool_call" in payload:
        return "agy"
    return "claude"


def _deny(harness: str, reason: str) -> int:
    if harness == "agy":
        print(json.dumps({"decision": "deny", "reason": f"Blocked: {reason}"}))
        return 0
    print(f"Blocked: {reason}", file=sys.stderr)
    return 2


def main() -> int:
    event = sys.argv[1] if len(sys.argv) > 1 else "PreToolUse"
    raw = sys.stdin.read() if not sys.stdin.isatty() else ""
    env_h = os.environ.get("TEAM_HARNESS", "").lower()
    if not raw.strip():
        return (
            _deny(env_h or "claude", "empty hook payload (fail-closed)")
            if event == "PreToolUse"
            else 0
        )
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return (
            _deny(env_h or "claude", "malformed hook JSON (fail-closed)")
            if event == "PreToolUse"
            else 0
        )
    if not isinstance(payload, dict):
        return (
            _deny(env_h or "claude", "non-object hook payload")
            if event == "PreToolUse"
            else 0
        )

    harness = _detect_harness(payload)
    if event != "PreToolUse":
        return 0

    try:
        repo_root = (
            safe_git_cmd(os.getcwd(), "rev-parse", "--show-toplevel").stdout.strip()
            or os.getcwd()
        )
        tc = payload.get("toolCall") or payload.get("tool_call") or {}
        ti = payload.get("tool_input") or (
            tc.get("args") if isinstance(tc, dict) else None
        )
        if not isinstance(ti, dict):
            return _deny(harness, "missing tool_input/args (fail-closed)")

        cmd = ti.get("command") or ti.get("cmd") or ""
        if isinstance(cmd, str) and cmd:
            for pat, reason in BLOCK_CMDS:
                if re.search(pat, cmd):
                    return _deny(harness, reason)
            for p in PROTECTED:
                pb = p.rstrip("/")
                if re.search(
                    rf"(?:^|[\s/'\"=]){re.escape(pb)}(?:$|[\s/'\"])", cmd
                ) and re.search(
                    r"(?:>|>>|\brm\b|\bmv\b|\bcp\b|\bsed\s+-i|\btee\b)", cmd
                ):
                    return _deny(harness, f"shell mutation of protected path ({p})")

        tool_name = str(
            payload.get("tool_name")
            or (tc.get("name") if isinstance(tc, dict) else "")
            or ""
        ).lower()
        target = (
            ti.get("path")
            or ti.get("file_path")
            or ti.get("TargetFile")
            or ti.get("target_file")
            or ""
        )
        if isinstance(target, str) and target:
            real_root = os.path.realpath(repo_root)
            abs_t = target if os.path.isabs(target) else os.path.join(real_root, target)
            try:
                real_t = safe_rel_path(
                    real_root, os.path.relpath(abs_t, real_root), allow_state=True
                )
            except ValueError as exc:
                return _deny(harness, str(exc))
            rel = os.path.relpath(real_t, real_root).replace("\\", "/")
            if tool_name in READ_TOOLS:
                if os.path.basename(rel).startswith(".env") or rel.startswith(".git/"):
                    return _deny(harness, f"secret read blocked ({rel})")
                return 0
            for p in PROTECTED:
                if rel == p.rstrip("/") or rel.startswith(p):
                    return _deny(harness, f"protected write blocked ({p})")
            fp = os.path.join(resolve_state_dir(repo_root), ".frozen-tests.json")
            if os.path.isfile(fp):
                with open(fp, encoding="utf-8") as f:
                    frozen = json.load(f).get("hashes") or {}
                if rel in frozen:
                    return _deny(harness, f"frozen test locked ({rel})")
        return 0
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        return _deny(harness, f"hook error ({exc})")


if __name__ == "__main__":
    sys.exit(main())
