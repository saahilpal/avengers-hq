"""Core single-run orchestration (<220 LOC): deterministic blueprint + cascade + post-turn gate + R=1 review."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from .agents import render_agent_preamble, select_agent
from .blackboard import append_event, create_run, update_run, upsert_subtask
from .context_slice import build_context_slice
from .lessons import add_lesson, reinforce_lesson, search_lessons
from .parallel import orchestrate_parallel, resume_paused_run
from .policy_hook import (
    check_post_turn_diff_gate,
    issue_pause_receipt,
    load_policy,
    snapshot_protected_tests,
    strip_untrusted_repo_configs,
)
from .roles import validate_handoff
from .runner import load_routes, run_cascade, run_cross_model_review
from .skills_loader import audit_skills, discover_target_files, select_skills
from .verify import (
    STATIC_SYSTEM_PREFIX,
    build_context_packet,
    ci_repair_loop,
    collect_full_diff,
    detect_verify_cmd,
    render_user_turn,
    run_deterministic_verify,
)
from .worktree import create_pre_ref, create_worktree, git, shadow_snapshot

__all__ = [
    "STATIC_SYSTEM_PREFIX",
    "audit_skills",
    "discover_target_files",
    "orchestrate_parallel",
    "orchestrate_run",
    "resume_paused_run",
    "run_deterministic_verify",
    "select_skills",
]


def _finalize_run(
    repo_root: Path,
    wt_dir: Path,
    run_id: str,
    subtask_id: str,
    goal: str,
    chosen_agent: Any,
    net_enabled: bool,
    attempts: list[Any],
    last: Any,
    v_ok: bool,
    v_out: str,
    metrics: dict[str, Any],
    lessons: list[dict[str, Any]],
    review: bool,
    sandbox: str,
    runner_override: Any,
) -> dict[str, Any]:
    rev_res = {"reviewed": False, "approved": True, "notes": ""}
    if v_ok and (review or metrics["loc_delta"] > 150 or metrics["files"] > 4):
        rev_res = run_cross_model_review(
            repo_root,
            wt_dir,
            run_id,
            goal,
            collect_full_diff(wt_dir),
            last.cli,
            sandbox=sandbox,
            runner_override=runner_override,
        )
        if rev_res["reviewed"] and not rev_res["approved"]:
            v_ok = False
            v_out += f"\n[R=1 Review Rejected ({rev_res['cli']})]\n{rev_res['notes']}"
    internal = {
        ".workrig-protected-tests.json",
        ".worktree-port",
        ".workrig-claude-settings.json",
    }
    changed = [
        ln[3:].strip().strip('"')
        for ln in git(wt_dir, "status", "--porcelain").stdout.splitlines()
        if ln.strip()
        and ln[3:].strip().strip('"') not in internal
        and "__pycache__" not in ln
        and ".pytest_cache" not in ln
    ]
    model_exit_warning = bool(not last.ok and v_ok and metrics["files"] > 0)
    final_status = (
        "NO_CHANGE"
        if not changed
        else ("PASSED" if (v_ok and (last.ok or model_exit_warning)) else "FAILED")
    )
    validate_handoff(
        "executor",
        {
            "status": "passed" if final_status == "PASSED" else "blocked",
            "files_changed": changed,
        },
    )
    append_event(
        repo_root,
        run_id,
        "verify",
        "passed" if v_ok else "failed",
        {
            "model_exit_warning": model_exit_warning,
            "files": metrics.get("files", 0),
            "loc_delta": metrics.get("loc_delta", 0),
        },
        subtask_id=subtask_id,
    )
    if rev_res["reviewed"]:
        rev_c = {
            "approved": bool(rev_res["approved"]),
            "findings": [rev_res["notes"]] if rev_res["notes"] else [],
        }
        validate_handoff("reviewer", rev_c)
        append_event(
            repo_root,
            run_id,
            "review",
            "passed" if rev_res["approved"] else "failed",
            rev_c,
            subtask_id=subtask_id,
        )
    if final_status == "FAILED":
        add_lesson(
            repo_root,
            f"Run {run_id} ({chosen_agent.name}) failed verify: {v_out[:180]}",
            origin=run_id,
        )
    for les in lessons:
        reinforce_lesson(repo_root, les["id"], helpful=(final_status == "PASSED"))
    dec = (
        f"Merge {wt_dir} or rollback: workrig rollback {run_id}"
        if final_status == "PASSED"
        else f"Inspect failure or run: workrig rollback {run_id}"
    )
    update_run(repo_root, run_id, status=final_status, next_decision=dec)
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
        "agent": chosen_agent.name,
        "internet_access": net_enabled,
        "worktree": str(wt_dir),
        "metrics": metrics,
        "review": rev_res,
        "model_exit_warning": model_exit_warning,
        "verify": v_out,
    }


def _execute_run(
    repo_root: Path,
    run_id: str,
    subtask_id: str,
    goal: str,
    mode: str,
    sandbox: str,
    cli: str,
    review: bool,
    unattended: bool,
    approved_receipt: dict[str, Any] | None,
    runner_override: Any,
    agent: str,
    internet: bool | None,
) -> dict[str, Any]:
    chosen = select_agent(repo_root, goal, explicit=agent)
    net_ok = chosen.internet_access if internet is None else internet
    preamble = render_agent_preamble(chosen, internet_enabled=net_ok)
    rc = {"agent": chosen.name, "confidence": 1.0 if agent != "auto" else 0.8}
    validate_handoff("router", rc)
    append_event(repo_root, run_id, "routing", "passed", rc, subtask_id=subtask_id)
    wt_dir = create_worktree(repo_root, run_id, subtask_id)
    strip_untrusted_repo_configs(wt_dir, load_policy(repo_root))
    prot = snapshot_protected_tests(wt_dir, load_policy(repo_root))
    (wt_dir / ".workrig-protected-tests.json").write_text(
        json.dumps(prot), encoding="utf-8"
    )
    file_slice = build_context_slice(
        wt_dir, goal, target_files=discover_target_files(wt_dir, goal)
    )
    lessons = search_lessons(repo_root, goal, limit=3)
    skills = select_skills(goal, limit=3, preferred=chosen.skills)
    v_cmd = " ".join(detect_verify_cmd(wt_dir))
    max_retries = int(
        load_routes(repo_root).get("defaults", {}).get("max_ci_retries", 2)
    )
    upsert_subtask(
        repo_root,
        subtask_id,
        run_id,
        chosen.preferred_tier,
        cli,
        "RUNNING",
        str(wt_dir),
    )
    attempts = run_cascade(
        repo_root,
        wt_dir,
        run_id,
        task_type="code",
        prompt_builder=lambda mode, rejected: render_user_turn(
            build_context_packet(
                run_id, subtask_id, goal, mode, file_slice, prot, v_cmd
            ),
            lessons,
            rejected,
            skills=skills,
            agent_preamble=preamble,
        ),
        cli_override=cli,
        mode_override=mode,
        sandbox=sandbox,
        unattended=unattended,
        subtask_id=subtask_id,
        runner_override=runner_override,
        internet_access=net_ok,
        preferred_tier=chosen.preferred_tier,
    )
    last = attempts[-1] if attempts else None
    if not last:
        update_run(
            repo_root, run_id, status="FAILED", next_decision="No CLI runner available."
        )
        return {"run_id": run_id, "status": "FAILED", "reason": "NO_CLI"}
    shadow_snapshot(wt_dir, run_id, turn=1)
    if "ESCALATE_BROKEN_TEST" in last.stdout:
        rid = issue_pause_receipt(repo_root, "post_turn_gate", {"run_id": run_id})
        update_run(
            repo_root,
            run_id,
            status="PAUSED",
            next_decision=f"Review broken test escalation | approve: workrig resume {run_id} --receipt {rid}",
        )
        upsert_subtask(
            repo_root, subtask_id, run_id, last.tier, last.cli, "ESCALATED", str(wt_dir)
        )
        return {
            "run_id": run_id,
            "status": "PAUSED",
            "reason": "ESCALATE_BROKEN_TEST",
            "receipt_id": rid,
        }
    ok_gate, gate_msg, metrics = check_post_turn_diff_gate(
        wt_dir, prot, load_policy(repo_root), approved_receipt=approved_receipt
    )
    append_event(
        repo_root,
        run_id,
        "policy_gate",
        "passed" if ok_gate else "blocked",
        {"message": gate_msg, "metrics": metrics},
        subtask_id=subtask_id,
    )
    if not ok_gate:
        st = "PAUSED" if gate_msg.startswith("PAUSE_BEFORE") else "FAILED"
        rid = (
            issue_pause_receipt(repo_root, "post_turn_gate", {"run_id": run_id})
            if st == "PAUSED"
            else ""
        )
        dec = (
            f"{gate_msg} | approve: workrig resume {run_id} --receipt {rid}"
            if rid
            else gate_msg
        )
        update_run(repo_root, run_id, status=st, next_decision=dec)
        upsert_subtask(
            repo_root,
            subtask_id,
            run_id,
            last.tier,
            last.cli,
            st,
            str(wt_dir),
            verify_stdout=gate_msg,
        )
        return {
            "run_id": run_id,
            "status": st,
            "reason": gate_msg,
            "receipt_id": rid,
            "metrics": metrics,
        }
    v_ok, v_out, ci_metrics = ci_repair_loop(
        repo_root,
        wt_dir,
        run_id,
        subtask_id,
        goal,
        file_slice,
        prot,
        v_cmd,
        lessons,
        skills,
        preamble,
        cli,
        mode,
        sandbox,
        unattended,
        approved_receipt,
        runner_override,
        net_ok,
        chosen.preferred_tier,
        max_retries,
        attempts,
    )
    final_metrics = ci_metrics if ci_metrics.get("files", 0) > 0 else metrics
    return _finalize_run(
        repo_root,
        wt_dir,
        run_id,
        subtask_id,
        goal,
        chosen,
        net_ok,
        attempts,
        attempts[-1] if attempts else last,
        v_ok,
        v_out,
        final_metrics,
        lessons,
        review,
        sandbox,
        runner_override,
    )


def orchestrate_run(
    repo_root: Path,
    goal: str,
    mode: str = "auto",
    sandbox: str = "seatbelt",
    cli: str = "auto",
    review: bool = False,
    unattended: bool = False,
    approved_receipt: dict[str, Any] | None = None,
    runner_override: Any = None,
    agent: str = "auto",
    internet: bool | None = None,
) -> dict[str, Any]:
    run_id, subtask_id = f"wr-{uuid.uuid4().hex[:8]}", "st-01"
    create_run(
        repo_root, run_id, goal, mode, sandbox, create_pre_ref(repo_root, run_id)
    )
    try:
        return _execute_run(
            repo_root,
            run_id,
            subtask_id,
            goal,
            mode,
            sandbox,
            cli,
            review,
            unattended,
            approved_receipt,
            runner_override,
            agent,
            internet,
        )
    except Exception as exc:  # noqa: BLE001
        update_run(repo_root, run_id, status="FAILED", next_decision=f"Error: {exc}")
        append_event(
            repo_root,
            run_id,
            "error",
            "failed",
            {"error": str(exc)},
            subtask_id=subtask_id,
        )
        return {"run_id": run_id, "status": "FAILED", "reason": str(exc)}
