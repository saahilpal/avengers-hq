"""Core orchestration loop (<500 LOC): deterministic blueprint + cascade + post-turn gate + R=1 review."""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import subprocess
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

from .agents import (
    render_agent_preamble,
    select_agent,
)
from .blackboard import (
    append_event,
    create_run,
    get_run_briefing,
    update_run,
    upsert_subtask,
)
from .context_slice import build_context_slice
from .lessons import add_lesson, reinforce_lesson, search_lessons
from .policy_hook import (
    check_post_turn_diff_gate,
    consume_pause_receipt,
    issue_pause_receipt,
    load_policy,
    snapshot_protected_tests,
    strip_untrusted_repo_configs,
    wrap_untrusted,
)
from .roles import validate_handoff
from .runner import load_routes, run_cascade, run_cross_model_review
from .token_budget import Budget, fit_prompt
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
        return ["python3", "-B", "-m", "unittest", "discover", "-s", "tests"]
    return ["python3", "-B", "-m", "unittest", "discover"]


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


def audit_skills(max_lines: int = 30) -> list[str]:
    """Validate all skills/*/SKILL.md files stay concise (<=max_lines) with valid frontmatter."""
    sroot = Path(__file__).resolve().parent.parent / "skills"
    issues: list[str] = []
    if not sroot.is_dir():
        return issues
    for sp in sorted(sroot.glob("*/SKILL.md")):
        lines = sp.read_text(encoding="utf-8", errors="ignore").splitlines()
        if len(lines) > max_lines:
            issues.append(f"{sp.parent.name}: {len(lines)} lines > {max_lines}")
        head = "\n".join(lines[:8])
        if "name:" not in head or "description:" not in head:
            issues.append(f"{sp.parent.name}: missing name/description frontmatter")
    return issues


def select_skills(
    goal: str, limit: int = 3, preferred: tuple[str, ...] | list[str] = ()
) -> list[str]:
    """Select at most `limit` focused SKILL.md playbooks using FTS5 BM25 + agent defaults."""
    sroot = Path(__file__).resolve().parent.parent / "skills"
    if not sroot.is_dir():
        return []
    docs: dict[str, str] = {
        sp.parent.name: sp.read_text(encoding="utf-8", errors="ignore").strip()
        for sp in sorted(sroot.glob("*/SKILL.md"))
    }
    if not docs:
        return []
    toks = re.findall(r"[a-z0-9]{2,}", goal.lower())
    picks: list[str] = []
    if toks:
        with closing(sqlite3.connect(":memory:")) as conn:
            conn.execute(
                "CREATE VIRTUAL TABLE s_fts USING fts5(name, body, tokenize='porter unicode61')"
            )
            for name, body in docs.items():
                conn.execute(
                    "INSERT INTO s_fts (name, body) VALUES (?, ?)", (name, body)
                )
            fq = " OR ".join(f'"{t}"' for t in toks[:12])
            try:
                rows = conn.execute(
                    "SELECT name FROM s_fts WHERE s_fts MATCH ? ORDER BY bm25(s_fts, 3.0, 1.0) LIMIT ?",
                    (fq, limit),
                ).fetchall()
                picks = [r[0] for r in rows]
            except sqlite3.OperationalError:
                picks = []
    for p in preferred:
        if p in docs and p not in picks and len(picks) < limit:
            picks.append(p)
    if not picks:
        picks = [k for k in ("tdd-blueprint", "debugging", "review-diff") if k in docs][
            :limit
        ]
    return [f"### Skill: {name}\n{docs[name]}" for name in picks[:limit]]


def discover_target_files(wt_dir: Path, goal: str, max_files: int = 4) -> list[str]:
    """Lightweight read-only rg scout locating candidate target files before context_slice."""
    if not shutil.which("rg"):
        return []
    toks = [
        t
        for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", goal)
        if t.lower() not in {"the", "and", "for", "with", "add", "fix", "test", "make"}
    ][:4]
    found: list[str] = []
    for tok in toks:
        p = subprocess.run(
            [
                "rg",
                "-l",
                "--glob",
                "!.git",
                "--glob",
                "!.workrig",
                "--",
                tok,
                str(wt_dir),
            ],
            check=False,
            text=True,
            capture_output=True,
        )
        for ln in p.stdout.splitlines():
            rel = str(Path(ln).resolve().relative_to(wt_dir.resolve()))
            if rel not in found:
                found.append(rel)
            if len(found) >= max_files:
                return found
    return found


def _collect_full_diff(wt_dir: Path) -> str:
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
            if rel in internal:
                continue
            p = wt_dir / rel
            if p.is_file():
                body = p.read_text(encoding="utf-8", errors="ignore")[:3000]
                chunks.append(f"--- /dev/null\n+++ b/{rel}\n{body}")
    return "\n".join(c for c in chunks if c)


def _render_user_turn(
    packet: dict[str, Any],
    lessons: list[dict[str, Any]],
    rejected: list[str],
    skills: list[str] | None = None,
    agent_preamble: str = "",
) -> str:
    """Inject all dynamic context (agent role, slice, lessons, skills, rejected approaches) into user turn only."""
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
        les_txt = "\n".join(f"- [{r['id']}] {r['text']}" for r in lessons)
        parts.append("## Relevant Lessons\n" + wrap_untrusted("lessons", les_txt))
    if rejected:
        parts.append(
            "## Rejected Approaches (do not repeat)\n"
            + "\n".join(f"- {r}" for r in rejected)
        )
    return fit_prompt(STATIC_SYSTEM_PREFIX, "\n\n".join(parts[1:]), Budget(8000, 0))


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
    run_id = f"wr-{uuid.uuid4().hex[:8]}"
    subtask_id = "st-01"
    pre_ref = create_pre_ref(repo_root, run_id)
    create_run(repo_root, run_id, goal, mode, sandbox, pre_ref)

    try:
        return _execute_run(
            repo_root=repo_root,
            run_id=run_id,
            subtask_id=subtask_id,
            goal=goal,
            mode=mode,
            sandbox=sandbox,
            cli=cli,
            review=review,
            unattended=unattended,
            approved_receipt=approved_receipt,
            runner_override=runner_override,
            agent=agent,
            internet=internet,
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


def _execute_run(
    *,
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
    chosen_agent = select_agent(repo_root, goal, explicit=agent)
    net_enabled = chosen_agent.internet_access if internet is None else internet
    agent_preamble = render_agent_preamble(chosen_agent, internet_enabled=net_enabled)
    router_contract = {
        "agent": chosen_agent.name,
        "confidence": 1.0 if agent != "auto" else 0.8,
    }
    validate_handoff("router", router_contract)
    append_event(
        repo_root, run_id, "routing", "passed", router_contract, subtask_id=subtask_id
    )

    wt_dir = create_worktree(repo_root, run_id, subtask_id)
    strip_untrusted_repo_configs(wt_dir, load_policy(repo_root))
    protected_tests = snapshot_protected_tests(wt_dir, load_policy(repo_root))
    (wt_dir / ".workrig-protected-tests.json").write_text(
        json.dumps(protected_tests), encoding="utf-8"
    )

    targets = discover_target_files(wt_dir, goal)
    file_slice = build_context_slice(wt_dir, goal, target_files=targets)
    lessons = search_lessons(repo_root, goal, limit=3)
    skills = select_skills(goal, limit=3, preferred=chosen_agent.skills)
    verify_cmd = " ".join(_detect_verify_cmd(wt_dir))
    routes = load_routes(repo_root)
    max_retries = int(routes.get("defaults", {}).get("max_ci_retries", 2))

    upsert_subtask(
        repo_root,
        subtask_id,
        run_id,
        chosen_agent.preferred_tier,
        cli,
        "RUNNING",
        str(wt_dir),
    )

    def _prompt_builder(mode: str, rejected: list[str]) -> str:
        pkt = _build_context_packet(
            run_id, subtask_id, goal, mode, file_slice, protected_tests, verify_cmd
        )
        return _render_user_turn(
            pkt, lessons, rejected, skills=skills, agent_preamble=agent_preamble
        )

    attempts = run_cascade(
        repo_root,
        wt_dir,
        run_id,
        task_type="code",
        prompt_builder=_prompt_builder,
        cli_override=cli,
        mode_override=mode,
        sandbox=sandbox,
        unattended=unattended,
        subtask_id=subtask_id,
        runner_override=runner_override,
        internet_access=net_enabled,
        preferred_tier=chosen_agent.preferred_tier,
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
        wt_dir,
        protected_tests,
        load_policy(repo_root),
        approved_receipt=approved_receipt,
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
        status = "PAUSED" if gate_msg.startswith("PAUSE_BEFORE") else "FAILED"
        rid = ""
        dec = gate_msg
        if status == "PAUSED":
            rid = issue_pause_receipt(repo_root, "post_turn_gate", {"run_id": run_id})
            dec = f"{gate_msg} | approve: workrig resume {run_id} --receipt {rid}"
        update_run(repo_root, run_id, status=status, next_decision=dec)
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
            "receipt_id": rid,
            "metrics": metrics,
        }

    # Deterministic verify with bounded CI repair retries
    v_ok, v_out = False, ""
    for ci_idx in range(max_retries + 1):
        v_ok, v_out = run_deterministic_verify(wt_dir)
        if v_ok or ci_idx >= max_retries:
            break
        repair_ctx = [
            f"CI_VERIFY_FAILED (retry {ci_idx + 1}/{max_retries}):\n{v_out[-1200:]}"
        ]
        rep_attempts = run_cascade(
            repo_root,
            wt_dir,
            run_id,
            task_type="ci_repair",
            prompt_builder=lambda mode, rejected, rc=repair_ctx: _render_user_turn(
                _build_context_packet(
                    run_id,
                    subtask_id,
                    goal,
                    mode,
                    file_slice,
                    protected_tests,
                    verify_cmd,
                ),
                lessons,
                rc + rejected,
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
            preferred_tier=chosen_agent.preferred_tier,
        )
        attempts.extend(rep_attempts)
        shadow_snapshot(wt_dir, run_id, turn=ci_idx + 2)
        ok_gate, gate_msg, metrics = check_post_turn_diff_gate(
            wt_dir,
            protected_tests,
            load_policy(repo_root),
            approved_receipt=approved_receipt,
        )
        if not ok_gate:
            v_ok, v_out = False, gate_msg
            break

    # R=1 cross-model diff-only review on --review or high-risk diffs
    diff_txt = _collect_full_diff(wt_dir)
    rev_res = {"reviewed": False, "approved": True, "notes": ""}
    if v_ok and (review or metrics["loc_delta"] > 150 or metrics["files"] > 4):
        rev_res = run_cross_model_review(
            repo_root,
            wt_dir,
            run_id,
            goal,
            diff_txt,
            last.cli,
            sandbox=sandbox,
            runner_override=runner_override,
        )
        if rev_res["reviewed"] and not rev_res["approved"]:
            v_ok = False
            v_out += f"\n[R=1 Review Rejected ({rev_res['cli']})]\n{rev_res['notes']}"

    # Some CLI adapters return nonzero after completing an edit (for example after
    # a transport/turn warning). Deterministic verification plus a bounded diff is
    # stronger evidence than that exit code; an unchanged or unverified worktree
    # remains failed.
    model_exit_warning = bool(not last.ok and v_ok and metrics["files"] > 0)
    internal = {
        ".workrig-protected-tests.json",
        ".worktree-port",
        ".workrig-claude-settings.json",
    }
    changed_files = [
        ln[3:].strip().strip('"')
        for ln in git(wt_dir, "status", "--porcelain").stdout.splitlines()
        if ln.strip()
        and ln[3:].strip().strip('"') not in internal
        and "__pycache__" not in ln
        and ".pytest_cache" not in ln
    ]
    if not changed_files:
        final_status = "NO_CHANGE"
    else:
        final_status = (
            "PASSED" if (v_ok and (last.ok or model_exit_warning)) else "FAILED"
        )
    exec_contract = {
        "status": "passed" if final_status == "PASSED" else "blocked",
        "files_changed": changed_files,
    }
    validate_handoff("executor", exec_contract)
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
        rev_contract = {
            "approved": bool(rev_res["approved"]),
            "findings": [rev_res["notes"]] if rev_res["notes"] else [],
        }
        validate_handoff("reviewer", rev_contract)
        append_event(
            repo_root,
            run_id,
            "review",
            "passed" if rev_res["approved"] else "failed",
            rev_contract,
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
        "agent": chosen_agent.name,
        "internet_access": net_enabled,
        "worktree": str(wt_dir),
        "metrics": metrics,
        "review": rev_res,
        "model_exit_warning": model_exit_warning,
        "verify": v_out,
    }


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
    from concurrent.futures import ThreadPoolExecutor

    run_id = f"wr-{uuid.uuid4().hex[:8]}"
    pre_ref = create_pre_ref(repo_root, run_id)
    create_run(
        repo_root,
        run_id,
        "parallel:" + ";".join(s["goal"][:30] for s in subtasks),
        mode,
        sandbox,
        pre_ref,
    )

    def _run_one(idx: int, spec: dict[str, Any]) -> dict[str, Any]:
        sid = spec.get("subtask_id") or f"st-{idx + 1:02d}"
        goal_txt = spec["goal"]
        ag = select_agent(
            repo_root,
            goal_txt,
            explicit=str(spec.get("agent", "auto")),
        )
        net_ok = bool(spec.get("internet_access", ag.internet_access))
        ag_preamble = render_agent_preamble(ag, internet_enabled=net_ok)
        ag_skills = select_skills(goal_txt, limit=3, preferred=ag.skills)

        wt_dir = create_worktree(repo_root, run_id, sid)
        strip_untrusted_repo_configs(wt_dir, load_policy(repo_root))
        protected = snapshot_protected_tests(wt_dir, load_policy(repo_root))
        file_slice = build_context_slice(
            wt_dir, goal_txt, target_files=spec.get("owned_files")
        )
        upsert_subtask(
            repo_root, sid, run_id, ag.preferred_tier, cli, "RUNNING", str(wt_dir)
        )

        def _pb(mode: str, rejected: list[str]) -> str:
            pkt = _build_context_packet(
                run_id,
                sid,
                goal_txt,
                mode,
                file_slice,
                protected,
                " ".join(_detect_verify_cmd(wt_dir)),
            )
            return _render_user_turn(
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
        internal = {".workrig-protected-tests.json", ".worktree-port"} | inc_set
        changed = [
            ln[3:].strip().strip('"')
            for ln in git(wt_dir, "status", "--porcelain").stdout.splitlines()
            if len(ln) >= 4 and ln[3:].strip().strip('"') not in internal
        ]
        owned = set(spec.get("owned_files") or [])
        out_of_scope = [f for f in changed if owned and f not in owned]
        v_ok, v_out = (
            run_deterministic_verify(wt_dir)
            if (last and last.ok and not out_of_scope)
            else (False, f"OUT_OF_SCOPE: {out_of_scope}")
        )
        if v_ok and review:
            diff_txt = _collect_full_diff(wt_dir)
            rev = run_cross_model_review(
                repo_root,
                wt_dir,
                run_id,
                spec["goal"],
                diff_txt,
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

    with ThreadPoolExecutor(max_workers=min(4, max(1, len(subtasks)))) as ex:
        results = list(ex.map(lambda p: _run_one(p[0], p[1]), enumerate(subtasks)))

    # Verify disjoint file modifications across parallel worktrees
    seen_files: set[str] = set()
    overlap: list[str] = []
    for r in results:
        for f in r["changed_files"]:
            if f in seen_files:
                overlap.append(f)
            seen_files.add(f)

    overall = (
        "PASSED"
        if (not overlap and all(r["status"] == "PASSED" for r in results))
        else "FAILED"
    )
    merged_wt_str = ""
    if overall == "PASSED" and results:
        merged_wt = create_worktree(repo_root, run_id, "merged")
        for r in results:
            src_wt = Path(r["worktree"])
            for rel in r["changed_files"]:
                src_f = src_wt / rel
                dst_f = merged_wt / rel
                if src_f.is_file():
                    dst_f.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_f, dst_f)
                elif not src_f.exists() and dst_f.exists():
                    dst_f.unlink()
        m_ok, _ = run_deterministic_verify(merged_wt)
        if not m_ok:
            overall = "FAILED"
        merged_wt_str = str(merged_wt)

    update_run(
        repo_root,
        run_id,
        status=overall,
        next_decision=f"Parallel overlap={overlap}"
        if overlap
        else f"Merge {merged_wt_str or 'worktrees'} or rollback: workrig rollback {run_id}",
    )
    return {
        "run_id": run_id,
        "status": overall,
        "overlap": overlap,
        "merged_worktree": merged_wt_str,
        "subtasks": results,
    }


def resume_paused_run(repo_root: Path, run_id: str, receipt_id: str) -> dict[str, Any]:
    """Consume single-use Pause-Before receipt and re-verify a PAUSED run."""
    brief = get_run_briefing(repo_root, run_id)
    if not brief:
        return {"run_id": run_id, "status": "FAILED", "reason": "UNKNOWN_RUN"}
    if not consume_pause_receipt(
        repo_root, receipt_id, "post_turn_gate", {"run_id": run_id}
    ):
        return {
            "run_id": run_id,
            "status": "FAILED",
            "reason": "INVALID_OR_USED_RECEIPT",
        }
    sub = brief["subtasks"][-1] if brief["subtasks"] else None
    if not sub:
        return {"run_id": run_id, "status": "FAILED", "reason": "NO_SUBTASK"}
    wt_dir = Path(sub["worktree_path"])
    protected = snapshot_protected_tests(wt_dir, load_policy(repo_root))
    ok_gate, gate_msg, metrics = check_post_turn_diff_gate(
        wt_dir,
        protected,
        load_policy(repo_root),
        approved_receipt={"receipt_id": receipt_id},
    )
    v_ok, v_out = run_deterministic_verify(wt_dir) if ok_gate else (False, gate_msg)
    final_status = "PASSED" if v_ok else "FAILED"
    update_run(
        repo_root,
        run_id,
        status=final_status,
        next_decision=f"Merge {wt_dir} or rollback: workrig rollback {run_id}",
    )
    upsert_subtask(
        repo_root,
        sub["subtask_id"],
        run_id,
        sub["tier"],
        sub["cli"],
        final_status,
        str(wt_dir),
        verify_stdout=v_out[-2000:],
    )
    return {
        "run_id": run_id,
        "status": final_status,
        "worktree": str(wt_dir),
        "metrics": metrics,
        "verify": v_out,
    }
