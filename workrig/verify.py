"""Deterministic verification, context-packet rendering, diff collection, and CI repair."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .policy_hook import check_post_turn_diff_gate, load_policy, wrap_untrusted
from .runner import run_cascade
from .token_budget import Budget, fit_prompt
from .worktree import git, shadow_snapshot

STATIC_SYSTEM_PREFIX = (
    "You are a focused systems engineer inside an isolated workrig git worktree.\n"
    "Rules:\n"
    "1. Use only the minimal diff needed for the goal.\n"
    "2. Never modify pre-existing protected test files; if a test is broken, output "
    "ESCALATE_BROKEN_TEST: <reason> and stop.\n"
    "3. Before finishing, run your verification command and include a PreCompletionChecklist.\n"
)


def detect_verify_cmd(wt_dir: Path) -> list[str]:
    if (wt_dir / "tests").is_dir():
        return ["python3", "-B", "-m", "unittest", "discover", "-s", "tests"]
    return ["python3", "-B", "-m", "unittest", "discover"]


def run_deterministic_verify(wt_dir: Path) -> tuple[bool, str]:
    """Deterministic blueprint verification outside the LLM: lint + tests."""
    outputs: list[str] = []
    if shutil.which("ruff"):
        r = subprocess.run(
            ["ruff", "check", "."],
            cwd=str(wt_dir),
            check=False,
            text=True,
            capture_output=True,
        )
        outputs.append(f"[ruff] rc={r.returncode}\n{r.stdout}{r.stderr}".strip())
        if r.returncode != 0:
            return False, "\n".join(outputs)
    cmd = detect_verify_cmd(wt_dir)
    t = subprocess.run(
        cmd, cwd=str(wt_dir), check=False, text=True, capture_output=True
    )
    outputs.append(
        f"[verify: {' '.join(cmd)}] rc={t.returncode}\n{t.stdout}{t.stderr}".strip()
    )
    return t.returncode == 0, "\n".join(outputs)


def build_context_packet(
    run_id: str,
    subtask_id: str,
    goal: str,
    mode: str,
    file_slice: str,
    protected_tests: list[str],
    verify_cmd: str,
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "subtask_id": subtask_id,
        "goal": goal,
        "mode": mode,
        "file_slice": file_slice,
        "constraints": [
            "Single-threaded writes inside worktree",
            "Do not modify protected pre-existing tests; emit ESCALATE_BROKEN_TEST if invalid",
        ],
        "verify_cmd": verify_cmd,
        "protected_paths": protected_tests,
        "output_schema": {
            "status": "ok|blocked|escalate_broken_test",
            "summary": "string",
            "files_changed": ["string"],
            "pre_completion_checklist": ["lint", "tests", "diff_scope"],
        },
    }


def collect_full_diff(wt_dir: Path) -> str:
    """Return tracked git diff plus untracked new files so R=1 review never sees an empty diff."""
    chunks = [git(wt_dir, "diff", "HEAD").stdout]
    internal = {
        ".workrig-protected-tests.json",
        ".worktree-port",
        ".workrig-claude-settings.json",
    }
    for line in git(wt_dir, "status", "--porcelain").stdout.splitlines():
        if line.startswith("?? "):
            rel = line[3:].strip().strip('"')
            if rel in internal or "__pycache__" in rel:
                continue
            p = wt_dir / rel
            if p.is_file():
                chunks.append(
                    f"--- /dev/null\n+++ b/{rel}\n{p.read_text(encoding='utf-8', errors='ignore')[:3000]}"
                )
    return "\n".join(c for c in chunks if c)


def render_user_turn(
    packet: dict[str, Any],
    lessons: list[dict[str, Any]],
    rejected: list[str],
    skills: list[str] | None = None,
    agent_preamble: str = "",
) -> str:
    safe_pkt = dict(packet)
    safe_pkt["file_slice"] = wrap_untrusted(
        "file_slice", str(packet.get("file_slice", ""))
    )
    parts = [STATIC_SYSTEM_PREFIX]
    if agent_preamble:
        parts.append(agent_preamble)
    parts.append(f"## Context Packet\n```json\n{json.dumps(safe_pkt, indent=2)}\n```")
    if skills:
        parts.append("## Playbooks\n" + "\n\n".join(skills[:3]))
    if lessons:
        parts.append(
            "## Relevant Lessons\n"
            + wrap_untrusted(
                "lessons", "\n".join(f"- [{r['id']}] {r['text']}" for r in lessons)
            )
        )
    if rejected:
        parts.append(
            "## Rejected Approaches (do not repeat)\n"
            + "\n".join(f"- {r}" for r in rejected)
        )
    return fit_prompt(STATIC_SYSTEM_PREFIX, "\n\n".join(parts[1:]), Budget(8000, 0))


def ci_repair_loop(
    repo_root: Path,
    wt_dir: Path,
    run_id: str,
    subtask_id: str,
    goal: str,
    file_slice: str,
    protected_tests: list[str],
    verify_cmd: str,
    lessons: list[dict[str, Any]],
    skills: list[str],
    agent_preamble: str,
    cli: str,
    mode: str,
    sandbox: str,
    unattended: bool,
    approved_receipt: dict[str, Any] | None,
    runner_override: Any,
    net_enabled: bool,
    preferred_tier: str,
    max_retries: int,
    attempts: list[Any],
) -> tuple[bool, str, dict[str, Any]]:
    v_ok, v_out = False, ""
    metrics: dict[str, Any] = {"files": 0, "loc_delta": 0}
    for ci_idx in range(max_retries + 1):
        v_ok, v_out = run_deterministic_verify(wt_dir)
        if v_ok or ci_idx >= max_retries:
            break
        rc = [f"CI_VERIFY_FAILED (retry {ci_idx + 1}/{max_retries}):\n{v_out[-1200:]}"]
        rep = run_cascade(
            repo_root,
            wt_dir,
            run_id,
            task_type="ci_repair",
            prompt_builder=lambda mode, rejected, r=rc: render_user_turn(
                build_context_packet(
                    run_id,
                    subtask_id,
                    goal,
                    mode,
                    file_slice,
                    protected_tests,
                    verify_cmd,
                ),
                lessons,
                r + rejected,
                skills=skills,
                agent_preamble=agent_preamble,
            ),
            cli_override=cli,
            mode_override=mode,
            sandbox=sandbox,
            unattended=unattended,
            subtask_id=subtask_id,
            runner_override=runner_override,
            internet_access=net_enabled,
            preferred_tier=preferred_tier,
        )
        attempts.extend(rep)
        shadow_snapshot(wt_dir, run_id, turn=ci_idx + 2)
        ok_gate, gate_msg, metrics = check_post_turn_diff_gate(
            wt_dir,
            protected_tests,
            load_policy(repo_root),
            approved_receipt=approved_receipt,
        )
        if not ok_gate:
            return False, gate_msg, metrics
    return v_ok, v_out, metrics
