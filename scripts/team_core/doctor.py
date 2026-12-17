"""Environment & live canary guard verification (`team doctor`)."""

import json
import os
import shutil
import subprocess
import sys

from .contracts import ToolResult


def _canary_hook(hook_py: str, payload: dict, env_harness: str) -> tuple[bool, str]:
    env = dict(os.environ, TEAM_HARNESS=env_harness)
    proc = subprocess.run(
        [sys.executable, hook_py, "PreToolUse"],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        env=env,
        timeout=10,
        check=False,
    )
    if env_harness == "agy":
        ok = proc.returncode == 0 and '"decision": "deny"' in proc.stdout
        return ok, "ENFORCED" if ok else "NOT ENFORCED"
    ok = proc.returncode == 2
    return ok, "ENFORCED" if ok else "NOT ENFORCED"


def run_doctor(repo_root: str, team_root: str) -> ToolResult:
    hook_py = os.path.join(team_root, "hooks/safety_hook.py")
    bins = {
        b: bool(shutil.which(b))
        for b in ("python3", "git", "ruff", "claude", "codex", "agy", "ollama")
    }
    configs = {
        "claude": os.path.isfile(
            os.path.join(repo_root, ".claude/settings.local.json")
        ),
        "codex": os.path.isfile(os.path.join(repo_root, ".codex/hooks.json")),
        "agy": os.path.isfile(os.path.join(repo_root, ".agents/hooks.json")),
    }
    canaries = {
        "claude_destructive_rm": _canary_hook(
            hook_py,
            {"tool_name": "Bash", "tool_input": {"command": "rm -rf /"}},
            "claude",
        )[1],
        "codex_frozen_write": _canary_hook(
            hook_py,
            {
                "tool_name": "Edit",
                "tool_input": {"path": ".team_state/.frozen-tests.json"},
            },
            "codex",
        )[1],
        "agy_toolcall_deny_json": _canary_hook(
            hook_py,
            {
                "toolCall": {
                    "name": "code_execution",
                    "args": {"command": "git push --force"},
                }
            },
            "agy",
        )[1],
        "fail_closed_empty_stdin": "ENFORCED"
        if subprocess.run(
            [sys.executable, hook_py, "PreToolUse"],
            input="",
            text=True,
            capture_output=True,
            check=False,
        ).returncode
        == 2
        else "NOT ENFORCED",
    }
    all_enforced = all(v == "ENFORCED" for v in canaries.values())
    return ToolResult(
        ok=all_enforced, data={"env": bins, "configs": configs, "canaries": canaries}
    )
