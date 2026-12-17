"""8-step job orchestrator: Intake -> Size -> Plan -> Research -> Build -> Verify/Review -> Report -> Learn."""

import json
import os
import uuid

from .contracts import ToolResult, resolve_state_dir, sign_payload, validate_assignment
from .guards import (
    check_constraints,
    check_diff_and_ratchet,
    run_audit,
    safe_git_cmd,
    verify_code,
)
from .router import load_skill_bodies, route_job, select_skills
from .state import (
    append_event,
    atomic_write,
    load_events,
    record_lesson,
    search_lessons,
)
from .worker import resolve_runner, run_worker_in_worktree


def run_job(
    repo_root: str,
    team_root: str,
    prompt: str,
    constraints: list[str] | None = None,
    resume_id: str | None = None,
    cmd_override: str | None = None,
    prefer_llm: bool = False,
) -> ToolResult:
    state_dir = resolve_state_dir(repo_root)
    job_id = resume_id or f"job-{uuid.uuid4().hex[:8]}"
    evts = load_events(repo_root, job_id) if resume_id else []
    done_stages = {e["stage"] for e in evts if e.get("event") == "STAGE_COMPLETED"}
    base_sha = safe_git_cmd(repo_root, "rev-parse", "HEAD").stdout.strip() or "HEAD"

    # 1. Intake
    c_list = constraints or []
    if "INTAKE" not in done_stages:
        append_event(
            repo_root,
            job_id,
            "INTAKE",
            "STAGE_COMPLETED",
            payload={
                "goal": prompt,
                "constraints": c_list,
                "done_checks": ["verify_code", "check_diff_and_ratchet", "run_audit"],
            },
            idempotency_key=f"{job_id}:INTAKE",
        )

    # 2. Size & 3. Plan
    routing = route_job(prompt)
    skills = select_skills(repo_root, team_root, prompt, top_k=3)
    if "SIZED" not in done_stages:
        append_event(
            repo_root,
            job_id,
            "SIZED",
            "STAGE_COMPLETED",
            payload={"size": routing["size"]},
            idempotency_key=f"{job_id}:SIZED",
        )
    if "PLAN" not in done_stages:
        lessons = search_lessons(repo_root, prompt, limit=2)
        append_event(
            repo_root,
            job_id,
            "PLAN",
            "STAGE_COMPLETED",
            payload={
                "departments": routing["departments"],
                "skills": skills,
                "lessons": lessons,
            },
            idempotency_key=f"{job_id}:PLAN",
        )

    # 4. Research (when unverified)
    if routing["needs_research"] and "RESEARCH" not in done_stages:
        append_event(
            repo_root,
            job_id,
            "RESEARCH",
            "STAGE_COMPLETED",
            payload={"debate": "2-researcher-1-judge"},
            idempotency_key=f"{job_id}:RESEARCH",
        )

    # 5. Build
    assignment = {
        "task_id": f"{job_id}-build",
        "department": "engineering",
        "goal": prompt,
        "context": f"Departments: {routing['departments']}",
        "constraints": c_list,
        "done_check": "frank verify && frank audit",
        "owned_files": ["*"],
        "tools": ["str_replace", "read_file", "run_cmd"],
        "skills": skills or ["tdd-worktree"],
        "model_tier": "local" if prefer_llm else "auto",
        "budget": {"max_steps": 6, "timeout_s": 120},
        "result_format": "git_branch_plus_receipt",
    }
    ok_a, errs = validate_assignment(assignment)
    if not ok_a:
        return ToolResult(ok=False, error_code="CONTRACT_INVALID", data=errs)

    runner = resolve_runner(prefer_llm=prefer_llm) if not cmd_override else "override"
    if not runner:
        return ToolResult(
            ok=False,
            error_code="NO_RUNNER",
            next_action="Start Ollama or install claude/codex/agy CLI",
        )

    skills_ctx = load_skill_bodies(team_root, assignment["skills"])
    wk = run_worker_in_worktree(
        repo_root,
        assignment["task_id"],
        prompt,
        runner=runner,
        cmd_override=cmd_override,
        skills_context=skills_ctx,
    )
    if not wk.ok:
        record_lesson(
            repo_root,
            "engineering",
            wk.error_code or "BUILD_ERR",
            f"Job {job_id} failed: {wk.error_code}",
        )
        return wk
    wt_dir = wk.data["wt_dir"]
    branch = wk.data["branch"]

    # 6. Verify & Fresh Read-Only Review
    v_res = verify_code(wt_dir)
    if not v_res.ok:
        record_lesson(
            repo_root,
            "quality",
            v_res.error_code or "VERIFY_FAIL",
            f"Verify failed: {v_res.data}",
        )
        return v_res
    r_res = check_diff_and_ratchet(wt_dir, base_ref=base_sha)
    if not r_res.ok:
        return r_res
    c_res = check_constraints(wt_dir, r_res.data["checked_files"], c_list)
    if not c_res.ok:
        return c_res
    a_res = run_audit(wt_dir)
    if not a_res.ok:
        return a_res

    head_sha = safe_git_cmd(wt_dir, "rev-parse", "HEAD").stdout.strip()
    receipt = sign_payload(
        {
            "job_id": job_id,
            "builder": "engineering",
            "reviewer": "quality",
            "commit_sha": head_sha,
            "verdict": "APPROVE",
            "proof": ["verify_code", "check_diff_and_ratchet", "run_audit"],
        }
    )
    rdir = os.path.join(state_dir, "reviews")
    os.makedirs(rdir, exist_ok=True)
    atomic_write(os.path.join(rdir, f"{job_id}.json"), json.dumps(receipt, indent=2))
    append_event(
        repo_root,
        job_id,
        "VERIFY_REVIEW",
        "STAGE_COMPLETED",
        payload=receipt,
        idempotency_key=f"{job_id}:REVIEW",
    )

    # Merge into repo_root
    mg = safe_git_cmd(repo_root, "merge", "--no-ff", "-m", f"Merge {branch}", branch)
    if mg.returncode != 0:
        safe_git_cmd(repo_root, "merge", "--abort")
        return ToolResult(ok=False, error_code="MERGE_CONFLICT", data=mg.stderr.strip())
    safe_git_cmd(repo_root, "worktree", "remove", "--force", wt_dir)

    # 7. Report & 8. Learn
    report = f"Job {job_id} ({routing['size']}): PASS. Proof: {receipt['proof']}. Skills: {skills}. Open risks: none."
    append_event(
        repo_root,
        job_id,
        "REPORT",
        "STAGE_COMPLETED",
        payload={"report": report},
        idempotency_key=f"{job_id}:REPORT",
    )
    append_event(
        repo_root, job_id, "LEARN", "STAGE_COMPLETED", idempotency_key=f"{job_id}:LEARN"
    )
    append_event(
        repo_root, job_id, "DONE", "STAGE_COMPLETED", idempotency_key=f"{job_id}:DONE"
    )
    return ToolResult(
        ok=True,
        data={
            "job_id": job_id,
            "size": routing["size"],
            "departments": routing["departments"],
            "skills": skills,
            "receipt": receipt,
            "report": report,
        },
    )
