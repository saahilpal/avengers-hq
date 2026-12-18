"""Parallel disjoint-worktree orchestration and PAUSED-run resume."""

from __future__ import annotations

import shutil
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from .agents import render_agent_preamble, select_agent
from .blackboard import create_run, get_run_briefing, update_run, upsert_subtask
from .context_slice import build_context_slice
from .policy_hook import (
    check_post_turn_diff_gate,
    consume_pause_receipt,
    load_policy,
    snapshot_protected_tests,
    strip_untrusted_repo_configs,
)
from .runner import run_cascade, run_cross_model_review
from .skills_loader import select_skills
from .worktree import create_pre_ref, create_worktree, git


def _changed_files(wt_dir: Path) -> list[str]:
    inc_file = wt_dir / ".worktreeinclude"
    inc_set = (
        {
            ln.strip()
            for ln in inc_file.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        }
        if inc_file.is_file()
        else set()
    )
    internal = {
        ".workrig-protected-tests.json",
        ".worktree-port",
        ".workrig-claude-settings.json",
    } | inc_set
    return [
        ln[3:].strip().strip('"')
        for ln in git(wt_dir, "status", "--porcelain", "-uall").stdout.splitlines()
        if len(ln) >= 4
        and ln[3:].strip().strip('"') not in internal
        and "__pycache__" not in ln
    ]


def _run_parallel_subtask(
    repo_root: Path,
    run_id: str,
    idx: int,
    spec: dict[str, Any],
    *,
    mode: str,
    sandbox: str,
    cli: str,
    review: bool,
    runner_override: Any,
) -> dict[str, Any]:
    from .verify import (
        build_context_packet,
        collect_full_diff,
        detect_verify_cmd,
        render_user_turn,
        run_deterministic_verify,
    )

    sid = spec.get("subtask_id") or f"st-{idx + 1:02d}"
    goal_txt = spec["goal"]
    ag = select_agent(repo_root, goal_txt, explicit=str(spec.get("agent", "auto")))
    net_ok = bool(spec.get("internet_access", ag.internet_access))
    ag_preamble = render_agent_preamble(ag, internet_enabled=net_ok)
    ag_skills = select_skills(goal_txt, limit=3, preferred=ag.skills)
    wt_dir = create_worktree(repo_root, run_id, sid)
    strip_untrusted_repo_configs(wt_dir, load_policy(repo_root))
    protected = snapshot_protected_tests(wt_dir, load_policy(repo_root))
    import json as _json

    (wt_dir / ".workrig-protected-tests.json").write_text(
        _json.dumps(protected), encoding="utf-8"
    )
    file_slice = build_context_slice(
        wt_dir, goal_txt, target_files=spec.get("owned_files")
    )
    upsert_subtask(
        repo_root, sid, run_id, ag.preferred_tier, cli, "RUNNING", str(wt_dir)
    )

    def _pb(mode: str, rejected: list[str]) -> str:
        pkt = build_context_packet(
            run_id,
            sid,
            goal_txt,
            mode,
            file_slice,
            protected,
            " ".join(detect_verify_cmd(wt_dir)),
        )
        return render_user_turn(
            pkt, [], rejected, skills=ag_skills, agent_preamble=ag_preamble
        )

    attempts = run_cascade(
        repo_root,
        wt_dir,
        run_id,
        task_type="parallel",
        prompt_builder=_pb,
        cli_override=cli,
        mode_override=mode,
        sandbox=sandbox,
        subtask_id=sid,
        runner_override=runner_override,
        internet_access=net_ok,
        preferred_tier=ag.preferred_tier,
    )
    last = attempts[-1] if attempts else None
    changed = _changed_files(wt_dir)
    owned = set(spec.get("owned_files") or [])
    out_of_scope = [f for f in changed if owned and f not in owned]
    ok_gate, gate_msg, _ = check_post_turn_diff_gate(
        wt_dir, protected, load_policy(repo_root)
    )
    if not last or not last.ok:
        v_ok, v_out = False, "SUBTASK_RUNNER_FAILED"
    elif out_of_scope:
        v_ok, v_out = False, f"OUT_OF_SCOPE: {out_of_scope}"
    elif not ok_gate:
        v_ok, v_out = False, gate_msg
    else:
        v_ok, v_out = run_deterministic_verify(wt_dir)
    if v_ok and review:
        rev = run_cross_model_review(
            repo_root,
            wt_dir,
            run_id,
            spec["goal"],
            collect_full_diff(wt_dir),
            last.cli if last else "agy",
            sandbox=sandbox,
            runner_override=runner_override,
        )
        if rev["reviewed"] and not rev["approved"]:
            v_ok = False
    st = "PASSED" if v_ok else "FAILED"
    upsert_subtask(
        repo_root,
        sid,
        run_id,
        last.tier if last else ag.preferred_tier,
        last.cli if last else cli,
        st,
        str(wt_dir),
        verify_stdout=v_out[-1000:],
    )
    return {
        "subtask_id": sid,
        "agent": ag.name,
        "internet_access": net_ok,
        "status": st,
        "worktree": str(wt_dir),
        "changed_files": changed,
    }


def _merge_disjoint(
    repo_root: Path, run_id: str, results: list[dict[str, Any]]
) -> tuple[str, str]:
    from .orchestrator import run_deterministic_verify

    merged_wt = create_worktree(repo_root, run_id, "merged")
    for r in results:
        src_wt = Path(r["worktree"])
        for rel in r["changed_files"]:
            src_f, dst_f = src_wt / rel, merged_wt / rel
            if src_f.is_symlink():
                raise RuntimeError(f"SYMLINK_DENIED: {rel}")
            if src_f.is_file():
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_f, dst_f)
            elif not src_f.exists() and dst_f.exists():
                dst_f.unlink()
    m_ok, _ = run_deterministic_verify(merged_wt)
    if m_ok:
        ok_gate, _, _ = check_post_turn_diff_gate(merged_wt, [], load_policy(repo_root))
        m_ok = ok_gate
    return ("PASSED" if m_ok else "FAILED"), str(merged_wt)


def orchestrate_parallel(
    repo_root: Path,
    subtasks: list[dict[str, Any]],
    mode: str = "auto",
    sandbox: str = "seatbelt",
    cli: str = "auto",
    review: bool = True,
    runner_override: Any = None,
) -> dict[str, Any]:
    """Run truly independent subtasks in isolated worktrees with disjoint owned_files enforcement."""
    if not subtasks:
        return {
            "run_id": "",
            "status": "FAILED",
            "reason": "NO_SUBTASKS",
            "overlap": [],
            "merged_worktree": "",
            "subtasks": [],
        }
    run_id = f"wr-{uuid.uuid4().hex[:8]}"
    create_run(
        repo_root,
        run_id,
        "parallel:" + ";".join(s["goal"][:30] for s in subtasks),
        mode,
        sandbox,
        create_pre_ref(repo_root, run_id),
    )
    try:
        with ThreadPoolExecutor(max_workers=min(4, max(1, len(subtasks)))) as ex:
            results = list(
                ex.map(
                    lambda p: _run_parallel_subtask(
                        repo_root,
                        run_id,
                        p[0],
                        p[1],
                        mode=mode,
                        sandbox=sandbox,
                        cli=cli,
                        review=review,
                        runner_override=runner_override,
                    ),
                    enumerate(subtasks),
                )
            )
    except Exception as exc:  # noqa: BLE001
        update_run(repo_root, run_id, status="FAILED", next_decision=f"Error: {exc}")
        return {
            "run_id": run_id,
            "status": "FAILED",
            "reason": str(exc),
            "overlap": [],
            "merged_worktree": "",
            "subtasks": [],
        }
    seen, overlap = set(), []
    for r in results:
        for f in r["changed_files"]:
            if f in seen:
                overlap.append(f)
            seen.add(f)
    overall = (
        "PASSED"
        if (not overlap and all(r["status"] == "PASSED" for r in results))
        else "FAILED"
    )
    merged_wt_str = ""
    if overall == "PASSED" and results:
        overall, merged_wt_str = _merge_disjoint(repo_root, run_id, results)
    dec = (
        f"Parallel overlap={overlap}"
        if overlap
        else f"Merge {merged_wt_str or 'worktrees'} or rollback: workrig rollback {run_id}"
    )
    update_run(repo_root, run_id, status=overall, next_decision=dec)
    return {
        "run_id": run_id,
        "status": overall,
        "overlap": overlap,
        "merged_worktree": merged_wt_str,
        "subtasks": results,
    }


def resume_paused_run(repo_root: Path, run_id: str, receipt_id: str) -> dict[str, Any]:
    """Consume single-use Pause-Before receipt and re-verify a PAUSED run."""
    from .orchestrator import run_deterministic_verify

    brief = get_run_briefing(repo_root, run_id)
    if not brief:
        return {"run_id": run_id, "status": "FAILED", "reason": "UNKNOWN_RUN"}
    if brief["run"]["status"] != "PAUSED":
        return {
            "run_id": run_id,
            "status": "FAILED",
            "reason": f"NOT_PAUSED: {brief['run']['status']}",
        }
    if not brief["subtasks"]:
        return {"run_id": run_id, "status": "FAILED", "reason": "NO_SUBTASKS"}
    if not consume_pause_receipt(
        repo_root, receipt_id, "post_turn_gate", {"run_id": run_id}
    ):
        return {
            "run_id": run_id,
            "status": "FAILED",
            "reason": "INVALID_OR_USED_RECEIPT",
        }
    sub = brief["subtasks"][-1]
    wt_dir = Path(sub["worktree_path"])
    pf = wt_dir / ".workrig-protected-tests.json"
    import json as _json

    protected = (
        _json.loads(pf.read_text(encoding="utf-8"))
        if pf.is_file()
        else snapshot_protected_tests(wt_dir, load_policy(repo_root))
    )
    ok_gate, gate_msg, _ = check_post_turn_diff_gate(
        wt_dir,
        protected,
        load_policy(repo_root),
        approved_receipt={"receipt_id": receipt_id},
    )
    if not ok_gate:
        return {"run_id": run_id, "status": "FAILED", "reason": gate_msg}
    v_ok, v_out = run_deterministic_verify(wt_dir)
    st = "PASSED" if v_ok else "FAILED"
    update_run(
        repo_root,
        run_id,
        status=st,
        next_decision=f"Merge {wt_dir} or rollback: workrig rollback {run_id}",
    )
    return {"run_id": run_id, "status": st, "verify": v_out}
