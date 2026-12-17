"""Core orchestration loop (<500 LOC): deterministic blueprint + cascade + post-turn gate + R=1 review."""

from __future__ import annotations

import json
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any

from .blackboard import create_run, update_run, upsert_subtask
from .context_slice import build_context_slice
from .lessons import add_lesson, search_lessons
from .policy_hook import (
    check_post_turn_diff_gate,
    load_policy,
    snapshot_protected_tests,
    strip_untrusted_repo_configs,
)
from .runner import load_routes, run_cascade, run_cross_model_review
from .worktree import create_pre_ref, create_worktree, git, shadow_snapshot

# Strictly immutable system prefix (never inject timestamps or dynamic state here)
STATIC_SYSTEM_PREFIX = (
    "You are a focused systems engineer inside an isolated workrig git worktree.\n"
    "Rules:\n"
    "1. Use only the minimal diff needed for the goal.\n"
    "2. Never modify pre-existing protected test files; if a test is broken, output "
    "ESCALATE_BROKEN_TEST: <reason> and stop.\n"
    "3. Before finishing, run your verification command and include a PreCompletionChecklist.\n"
)


def _detect_verify_cmd(wt_dir: Path) -> list[str]:
    if (wt_dir / "tests").is_dir():
        return ["python3", "-m", "unittest", "discover", "-s", "tests"]
    if (wt_dir / "scripts" / "test_guards_and_harness.py").is_file():
        return ["python3", "scripts/test_guards_and_harness.py"]
    return ["python3", "-m", "unittest", "discover"]


def run_deterministic_verify(wt_dir: Path) -> tuple[bool, str]:
    """Deterministic blueprint verification outside the LLM: lint + py_compile + tests."""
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

    cmd = _detect_verify_cmd(wt_dir)
    t = subprocess.run(
        cmd, cwd=str(wt_dir), check=False, text=True, capture_output=True
    )
    outputs.append(
        f"[verify: {' '.join(cmd)}] rc={t.returncode}\n{t.stdout}{t.stderr}".strip()
    )
    return t.returncode == 0, "\n".join(outputs)


def _build_context_packet(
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


def _render_user_turn(
    packet: dict[str, Any], lessons: list[dict[str, Any]], rejected: list[str]
) -> str:
    """Inject all dynamic context (slice, lessons, rejected approaches) into user turn only."""
    parts = [
        STATIC_SYSTEM_PREFIX,
        f"## Context Packet\n```json\n{json.dumps(packet, indent=2)}\n```",
    ]
    if lessons:
        les_txt = "\n".join(f"- [{r['id']}] {r['text']}" for r in lessons)
        parts.append(f"## Relevant Lessons\n{les_txt}")
    if rejected:
        parts.append(
            "## Rejected Approaches (do not repeat)\n"
            + "\n".join(f"- {r}" for r in rejected)
        )
    return "\n\n".join(parts)


def orchestrate_run(
    repo_root: Path,
    goal: str,
    mode: str = "auto",
    sandbox: str = "seatbelt",
    cli: str = "auto",
    review: bool = False,
    runner_override: Any = None,
) -> dict[str, Any]:
    run_id = f"wr-{uuid.uuid4().hex[:8]}"
    subtask_id = "st-01"
    pre_ref = create_pre_ref(repo_root, run_id)
    create_run(repo_root, run_id, goal, mode, sandbox, pre_ref)

    wt_dir = create_worktree(repo_root, run_id, subtask_id)
    strip_untrusted_repo_configs(wt_dir, load_policy(repo_root))
    protected_tests = snapshot_protected_tests(wt_dir, load_policy(repo_root))
    (wt_dir / ".workrig-protected-tests.json").write_text(
        json.dumps(protected_tests), encoding="utf-8"
    )

    file_slice = build_context_slice(wt_dir, goal)
    lessons = search_lessons(repo_root, goal, limit=3)
    verify_cmd = " ".join(_detect_verify_cmd(wt_dir))
    routes = load_routes(repo_root)
    max_retries = int(routes.get("defaults", {}).get("max_ci_retries", 2))

    upsert_subtask(repo_root, subtask_id, run_id, "fast", cli, "RUNNING", str(wt_dir))

    def _prompt_builder(mode: str, rejected: list[str]) -> str:
        pkt = _build_context_packet(
            run_id, subtask_id, goal, mode, file_slice, protected_tests, verify_cmd
        )
        return _render_user_turn(pkt, lessons, rejected)

    attempts = run_cascade(
        repo_root,
        wt_dir,
        run_id,
        task_type="code",
        prompt_builder=_prompt_builder,
        cli_override=cli,
        mode_override=mode,
        sandbox=sandbox,
        runner_override=runner_override,
    )
    last = attempts[-1] if attempts else None
    if not last:
        update_run(
            repo_root, run_id, status="FAILED", next_decision="No CLI runner available."
        )
        return {"run_id": run_id, "status": "FAILED", "reason": "NO_CLI"}

    shadow_snapshot(wt_dir, run_id, turn=1)

    if "ESCALATE_BROKEN_TEST" in last.stdout:
        update_run(
            repo_root,
            run_id,
            status="PAUSED",
            next_decision="Review broken test escalation.",
        )
        upsert_subtask(
            repo_root, subtask_id, run_id, last.tier, last.cli, "ESCALATED", str(wt_dir)
        )
        return {"run_id": run_id, "status": "PAUSED", "reason": "ESCALATE_BROKEN_TEST"}

    # CLI-agnostic post-turn git-diff gate
    ok_gate, gate_msg, metrics = check_post_turn_diff_gate(
        wt_dir, protected_tests, load_policy(repo_root)
    )
    if not ok_gate:
        status = "PAUSED" if gate_msg.startswith("PAUSE_BEFORE") else "FAILED"
        update_run(repo_root, run_id, status=status, next_decision=gate_msg)
        upsert_subtask(
            repo_root,
            subtask_id,
            run_id,
            last.tier,
            last.cli,
            status,
            str(wt_dir),
            verify_stdout=gate_msg,
        )
        return {
            "run_id": run_id,
            "status": status,
            "reason": gate_msg,
            "metrics": metrics,
        }

    # Deterministic verify (with max_ci_retries budget tracking)
    v_ok, v_out = False, ""
    for _ in range(max_retries + 1):
        v_ok, v_out = run_deterministic_verify(wt_dir)
        if v_ok:
            break

    # R=1 cross-model diff-only review on --review or high-risk diffs
    diff_txt = git(wt_dir, "diff", "HEAD").stdout
    rev_res = {"reviewed": False, "approved": True, "notes": ""}
    if v_ok and (review or metrics["loc_delta"] > 150 or metrics["files"] > 4):
        rev_res = run_cross_model_review(
            repo_root,
            wt_dir,
            run_id,
            goal,
            diff_txt,
            last.cli,
            runner_override=runner_override,
        )
        if rev_res["reviewed"] and not rev_res["approved"]:
            v_ok = False
            v_out += f"\n[R=1 Review Rejected ({rev_res['cli']})]\n{rev_res['notes']}"

    final_status = "PASSED" if (last.ok and v_ok) else "FAILED"
    if final_status == "FAILED":
        add_lesson(
            repo_root, f"Run {run_id} failed verify: {v_out[:180]}", origin=run_id
        )
    next_dec = (
        f"Merge {wt_dir} or rollback: workrig rollback {run_id}"
        if final_status == "PASSED"
        else f"Inspect failure or run: workrig rollback {run_id}"
    )
    update_run(repo_root, run_id, status=final_status, next_decision=next_dec)
    upsert_subtask(
        repo_root,
        subtask_id,
        run_id,
        last.tier,
        last.cli,
        final_status,
        str(wt_dir),
        verify_stdout=v_out[-2000:],
        rejected_approaches=[
            f"{a.tier}/{a.cli}:{a.returncode}" for a in attempts if not a.ok
        ],
    )
    return {
        "run_id": run_id,
        "status": final_status,
        "worktree": str(wt_dir),
        "metrics": metrics,
        "review": rev_res,
        "verify": v_out,
    }
