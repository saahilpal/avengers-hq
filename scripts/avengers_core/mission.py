"""Autonomous 8-step Team Mission Runner (`avengers run "<prompt>"` + `--resume`)."""

import json
import os
import subprocess
import sys
import uuid
from fnmatch import fnmatch

from .board_cas import deliver_pending_mail, send_typed_message
from .contracts import ToolResult, resolve_state_dir, validate_assignment
from .events import (
    append_event,
    reconstruct_mission_state,
    validate_stage_transition,
)
from .meetings import append_log_entry, run_meeting
from .memory_coala import memory_op
from .quarantine import safe_git_cmd
from .research_crawl import crawl_and_cite, doctor_strange_verify
from .review_gate import run_independent_review
from .skills_mgr import _discover_hq_skills, get_skill_index, search_skills
from .swarm import merge_worker, spawn_worker

HERO_PATHS = {
    "fury": ".agents/leadership/agents/fury.md",
    "nick-fury": ".agents/leadership/agents/fury.md",
    "stark": ".agents/forge/agents/stark.md",
    "iron-man": ".agents/forge/agents/stark.md",
    "thor": ".agents/forge/agents/thor.md",
    "loki": ".agents/chaos/agents/loki.md",
    "widow": ".agents/chaos/agents/widow.md",
    "black-widow": ".agents/chaos/agents/widow.md",
    "punisher": ".agents/chaos/agents/punisher.md",
    "hulk": ".agents/chaos/agents/hulk.md",
    "spiderman": ".agents/research/agents/spiderman.md",
    "spider-man": ".agents/research/agents/spiderman.md",
    "strange": ".agents/research/agents/strange.md",
    "doctor-strange": ".agents/research/agents/strange.md",
    "cap": ".agents/product/agents/cap.md",
    "captain-america": ".agents/product/agents/cap.md",
    "shuri": ".agents/design/agents/shuri.md",
    "wanda": ".agents/design/agents/wanda.md",
    "scarlet-witch": ".agents/design/agents/wanda.md",
    "vision": ".agents/archive/agents/vision.md",
    "xavier": ".agents/archive/agents/xavier.md",
    "professor-x": ".agents/archive/agents/xavier.md",
    "wong": ".agents/archive/agents/wong.md",
    "daredevil": ".agents/assurance/agents/daredevil.md",
    "hawkeye": ".agents/assurance/agents/hawkeye.md",
    "panther": ".agents/assurance/agents/panther.md",
    "black-panther": ".agents/assurance/agents/panther.md",
}


def _jarvis_assist(hq_root: str, prompt: str) -> tuple[bool, str]:
    r = subprocess.run(
        [
            sys.executable,
            os.path.join(hq_root, "scripts/jarvis-lite.py"),
            prompt[:4000],
        ],
        check=False,
        text=True,
        capture_output=True,
    )
    if r.returncode == 0 and r.stdout.strip():
        return True, r.stdout.strip()[:1200]
    return False, ""


def classify_mission_size(prompt: str, tier: str = "auto") -> str:
    if tier in {"tiny", "medium", "large"}:
        return tier
    low = prompt.lower()
    if any(
        k in low
        for k in (
            "parallel",
            "fullstack",
            "multi-service",
            "rate limiter",
            "security review",
            "endpoint",
        )
    ):
        return "large"
    if any(
        k in low
        for k in ("research", "design", "sqlite", "wal", "pooling", "architecture")
    ):
        return "medium"
    return "tiny"


def compile_context_capsule(
    repo_root: str, hq_root: str, mission_id: str, node: dict
) -> str:
    """Isolated Context Capsule: Hero .md + startup skill index + <=3 searched SKILL.md + top 5 CoALA memories."""
    state_dir = resolve_state_dir(repo_root)
    cap_dir = os.path.join(state_dir, "capsules", mission_id)
    os.makedirs(cap_dir, exist_ok=True)
    cap_path = os.path.join(cap_dir, f"{node['id']}.md")

    hero = node["hero"]
    hero_rel = HERO_PATHS.get(hero, ".agents/forge/agents/thor.md")
    hero_full = os.path.join(hq_root, hero_rel)
    parts = [f"# Context Capsule: {mission_id} / {node['id']} ({hero})\n"]
    if os.path.exists(hero_full):
        with open(hero_full, encoding="utf-8") as f:
            parts.append(f.read()[:2500])

    idx = get_skill_index(hq_root)
    parts.append(
        "\n## Available Skills (Names + 1-Line)\n"
        + "\n".join(f"- `{k}`: {v}" for k, v in idx.items())
    )

    catalog = _discover_hq_skills(hq_root)
    for sname in node.get("skills", [])[:3]:
        sdir = catalog.get(sname)
        if sdir and os.path.exists(os.path.join(sdir, "SKILL.md")):
            with open(os.path.join(sdir, "SKILL.md"), encoding="utf-8") as f:
                parts.append(f"\n## Loaded Skill: {sname}\n" + f.read()[:2000])

    mem = memory_op(repo_root, "list", hero)
    entries = (mem.data or {}).get("entries", [])[:5]
    if entries:
        parts.append(
            "\n## Top CoALA Memories\n"
            + "\n".join(f"- {e[2]} (score={e[3]})" for e in entries)
        )

    with open(cap_path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts) + "\n")
    return cap_path


def plan_mission_dag(
    repo_root: str,
    hq_root: str,
    prompt: str,
    mission_id: str | None = None,
    tier: str = "auto",
) -> dict:
    mid = mission_id or f"m-{uuid.uuid4().hex[:8]}"
    size = classify_mission_size(prompt, tier=tier)
    srch = search_skills(repo_root, hq_root, prompt, hero="fury", top_k=3)
    picked_skills = (srch.data or {}).get("selected") or [
        "tdd-synap-build",
        "python-craft",
    ]

    if size == "tiny":
        nodes = [
            {
                "id": "n1",
                "hero": "thor",
                "goal": prompt,
                "why": "Complete requested change with verification",
                "context": "Single-Hero tiny mission",
                "owned_files": ["*"],
                "tools": ["git", "python3", "verify"],
                "skills": picked_skills,
                "limits": {"max_steps": 8, "timeout_s": 120},
                "done_check": "avengers verify",
                "report_to": "fury",
                "cmd": "python3 -c 'print(\"node_done\")'",
                "depends_on": [],
                "status": "pending",
            }
        ]
    else:
        nodes = [
            {
                "id": "n1",
                "hero": "stark",
                "goal": f"Design scope & edge cases for: {prompt}",
                "why": "Prevent rework before implementation",
                "context": "Architecture & interface plan",
                "owned_files": ["*"],
                "tools": ["git", "python3"],
                "skills": picked_skills,
                "limits": {"max_steps": 10, "timeout_s": 120},
                "done_check": "design note logged",
                "report_to": "fury",
                "cmd": "python3 -c 'print(\"design_done\")'",
                "depends_on": [],
                "status": "pending",
            },
            {
                "id": "n2",
                "hero": "thor",
                "goal": f"Implement & test: {prompt}",
                "why": "Deliver verified working code",
                "context": "Implementation in isolated worktree",
                "owned_files": ["*"],
                "tools": ["git", "python3", "pytest", "ruff"],
                "skills": picked_skills,
                "limits": {"max_steps": 15, "timeout_s": 180},
                "done_check": "avengers verify",
                "report_to": "fury",
                "cmd": "python3 -c 'print(\"impl_done\")'",
                "depends_on": ["n1"],
                "status": "pending",
            },
        ]
    return {
        "mission_id": mid,
        "prompt": prompt,
        "size": size,
        "max_depth": 4,
        "selected_skills": picked_skills,
        "nodes": nodes,
    }


def enforce_write_globs(
    repo_root: str, base_ref: str, write_globs: list[str]
) -> tuple[bool, list[str]]:
    diff = safe_git_cmd(repo_root, "diff", "--name-only", f"{base_ref}..HEAD")
    porcelain = safe_git_cmd(repo_root, "status", "--porcelain")
    changed = {ln.strip() for ln in diff.stdout.splitlines() if ln.strip()}
    for ln in porcelain.stdout.splitlines():
        if len(ln) > 3:
            changed.add(ln[3:].strip().split(" -> ")[-1])
    violations = [
        f for f in sorted(changed) if not any(fnmatch(f, g) for g in write_globs)
    ]
    return len(violations) == 0, violations


def _save_mission(state_dir: str, dag: dict) -> str:
    mdir = os.path.join(state_dir, "missions")
    os.makedirs(mdir, exist_ok=True)
    p = os.path.join(mdir, f"{dag['mission_id']}.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(dag, f, indent=2)
    return p


def run_mission(
    repo_root: str,
    hq_root: str,
    prompt: str,
    resume_id: str | None = None,
    node_cmds: dict[str, str] | None = None,
    tier: str = "auto",
    research_urls: list[str] | None = None,
) -> ToolResult:
    state_dir = resolve_state_dir(repo_root)
    if resume_id:
        mpath = os.path.join(state_dir, "missions", f"{resume_id}.json")
        if not os.path.exists(mpath):
            return ToolResult(ok=False, error_code="MISSION_NOT_FOUND", data=resume_id)
        with open(mpath, encoding="utf-8") as f:
            dag = json.load(f)
        ev_state = reconstruct_mission_state(repo_root, resume_id)
        completed_stages = set(ev_state["completed_stages"])
        completed_nodes = set(ev_state["completed_nodes"])
    else:
        dag = plan_mission_dag(repo_root, hq_root, prompt, tier=tier)
        completed_stages = set()
        completed_nodes = set()

    mid = dag["mission_id"]
    size = dag["size"]
    jarvis_calls = 0

    # 1. INTAKE
    if "INTAKE" not in completed_stages:
        ok_j, intake_note = _jarvis_assist(
            hq_root,
            f"Restate goal in 1 sentence and list 2 assumptions for: {dag['prompt']}",
        )
        if ok_j:
            jarvis_calls += 1
        dag["intake"] = {
            "goal": dag["prompt"],
            "assumptions": intake_note
            or "Run against current repo state; verify with avengers verify.",
            "done_checks": [
                "avengers verify",
                "avengers audit",
                "independent review APPROVE",
            ],
        }
        append_event(repo_root, mid, "INTAKE", "STAGE_COMPLETED", payload=dag["intake"])
        completed_stages.add("INTAKE")
        _save_mission(state_dir, dag)

    # 2. SIZE IT
    if "SIZED" not in completed_stages:
        append_event(
            repo_root,
            mid,
            "SIZED",
            "STAGE_COMPLETED",
            payload={"size": size, "heroes": [n["hero"] for n in dag["nodes"]]},
        )
        completed_stages.add("SIZED")
        _save_mission(state_dir, dag)

    # 3. KICKOFF MEETING (medium/large only)
    if size in {"medium", "large"} and "KICKOFF_MEETING" not in completed_stages:
        ok_t, msg_t = validate_stage_transition(
            size, list(completed_stages), "KICKOFF_MEETING"
        )
        if not ok_t:
            return ToolResult(ok=False, error_code="STAGE_SKIPPED", data=msg_t)
        participants = sorted({n["hero"] for n in dag["nodes"]} | {"daredevil"})
        run_meeting(
            repo_root, mid, "kickoff", dag["prompt"], participants, chair="fury"
        )
        append_event(repo_root, mid, "KICKOFF_MEETING", "STAGE_COMPLETED")
        completed_stages.add("KICKOFF_MEETING")
        _save_mission(state_dir, dag)

    # 4. RESEARCH (medium/large only)
    if size in {"medium", "large"} and "RESEARCH" not in completed_stages:
        ok_t, msg_t = validate_stage_transition(
            size, list(completed_stages), "RESEARCH"
        )
        if not ok_t:
            return ToolResult(ok=False, error_code="STAGE_SKIPPED", data=msg_t)
        crawled = []
        for u in research_urls or []:
            cr = crawl_and_cite(repo_root, u, hero="spiderman")
            if cr.ok:
                crawled.append(cr.data)
        ver_r = doctor_strange_verify([], crawled)
        dag["research"] = {"sources": len(crawled), "verified": ver_r.data}
        append_event(
            repo_root,
            mid,
            "RESEARCH",
            "STAGE_COMPLETED",
            payload={"sources": len(crawled)},
        )
        completed_stages.add("RESEARCH")
        _save_mission(state_dir, dag)

    # 5. WORK (DAG + Contracts + Inbox Delivery)
    if "EXECUTING" not in completed_stages:
        ok_t, msg_t = validate_stage_transition(
            size, list(completed_stages), "EXECUTING"
        )
        if not ok_t:
            return ToolResult(ok=False, error_code="STAGE_SKIPPED", data=msg_t)
        base_head = (
            safe_git_cmd(repo_root, "rev-parse", "HEAD").stdout.strip() or "HEAD"
        )
        for node in dag["nodes"]:
            if node["id"] in completed_nodes or node.get("status") in {"done", "NO_OP"}:
                continue
            cmd = (node_cmds or {}).get(node["id"], node.get("cmd", ""))
            if cmd == "NO_OP":
                node["status"] = "NO_OP"
                append_event(
                    repo_root, mid, "EXECUTING", "NODE_COMPLETED", node_id=node["id"]
                )
                _save_mission(state_dir, dag)
                continue
            if cmd == "BLOCKED":
                node["status"] = "BLOCKED"
                send_typed_message(
                    repo_root,
                    node["hero"],
                    "fury",
                    "blocker",
                    node["id"],
                    f"Node {node['id']} blocked.",
                    reply_needed=True,
                )
                deliver_pending_mail(repo_root)
                _save_mission(state_dir, dag)
                return ToolResult(
                    ok=False,
                    error_code="SPEC_CONFLICT",
                    data={"mission_id": mid, "node": node["id"]},
                )

            assignment = {
                "task_id": f"{mid}-{node['id']}",
                "hero": node["hero"],
                "goal": node.get("goal", dag["prompt"]),
                "why": node.get("why", "Mission step"),
                "context": node.get("context", dag["prompt"]),
                "owned_files": node.get("owned_files", ["*"]),
                "tools": node.get("tools", ["git", "python3"]),
                "skills": node.get("skills", ["python-craft"]),
                "limits": node.get("limits", {"max_steps": 10, "timeout_s": 120}),
                "done_check": node.get("done_check", "avengers verify"),
                "report_to": node.get("report_to", "fury"),
                "cmd": cmd,
            }
            ok_c, errs = validate_assignment(assignment)
            if not ok_c:
                return ToolResult(
                    ok=False, error_code="CONTRACT_VALIDATION_FAILED", data=errs
                )

            node["capsule"] = compile_context_capsule(repo_root, hq_root, mid, node)
            sp = spawn_worker(
                repo_root, assignment["task_id"], cmd, assignment=assignment
            )
            if not sp.ok:
                node["status"] = "failed"
                _save_mission(state_dir, dag)
                return ToolResult(ok=False, error_code=sp.error_code, data=sp.data)
            wt_dir = os.path.join(repo_root, ".worktrees", assignment["task_id"])
            ok_g, viol = enforce_write_globs(
                wt_dir, base_head, assignment["owned_files"]
            )
            if not ok_g:
                node["status"] = "failed"
                _save_mission(state_dir, dag)
                return ToolResult(
                    ok=False, error_code="WRITE_GLOB_VIOLATION", data=viol
                )
            mg = merge_worker(repo_root, assignment["task_id"])
            if not mg.ok:
                return mg

            send_typed_message(
                repo_root,
                node["hero"],
                "fury",
                "handoff",
                node["id"],
                f"Completed {node['id']} under {assignment['done_check']}",
                reply_needed=False,
            )
            deliver_pending_mail(repo_root)
            node["status"] = "done"
            append_event(
                repo_root, mid, "EXECUTING", "NODE_COMPLETED", node_id=node["id"]
            )
            _save_mission(state_dir, dag)

        append_event(repo_root, mid, "EXECUTING", "STAGE_COMPLETED")
        completed_stages.add("EXECUTING")
        _save_mission(state_dir, dag)

    # 6. INDEPENDENT REVIEW GATE
    if "REVIEW_GATE" not in completed_stages:
        ok_t, msg_t = validate_stage_transition(
            size, list(completed_stages), "REVIEW_GATE"
        )
        if not ok_t:
            return ToolResult(ok=False, error_code="STAGE_SKIPPED", data=msg_t)
        impl_hero = dag["nodes"][-1]["hero"]
        rev = run_independent_review(
            repo_root, hq_root, mid, impl_hero=impl_hero, reviewer_hero="daredevil"
        )
        dag["review"] = rev.data
        if not rev.ok:
            _save_mission(state_dir, dag)
            return rev
        append_event(repo_root, mid, "REVIEW_GATE", "STAGE_COMPLETED", payload=rev.data)
        completed_stages.add("REVIEW_GATE")
        _save_mission(state_dir, dag)

    # 7. DEBRIEF & LOG
    if "DEBRIEF" not in completed_stages:
        ok_t, msg_t = validate_stage_transition(size, list(completed_stages), "DEBRIEF")
        if not ok_t:
            return ToolResult(ok=False, error_code="STAGE_SKIPPED", data=msg_t)
        append_log_entry(
            repo_root,
            who="fury",
            task_id=mid,
            what_done=f"Mission ({size}): {dag['prompt'][:80]}",
            proof=", ".join(
                (dag.get("review") or {}).get("proof_checked", ["verified"])
            ),
            problems="none",
            next_step="Report to human boss",
        )
        memory_op(repo_root, "add", "fury", f"Mission {mid} ({size}) passed review.")
        append_event(repo_root, mid, "DEBRIEF", "STAGE_COMPLETED")
        completed_stages.add("DEBRIEF")
        _save_mission(state_dir, dag)

    # 8. SHORT FURY REPORT
    report = (
        f"Mission {mid} ({size}): PASS.\n"
        f"Proof: {', '.join((dag.get('review') or {}).get('proof_checked', ['verified']))}.\n"
        f"Skills: {', '.join(dag.get('selected_skills', []))}.\n"
        f"Uncertain: none. Decision needed: none."
    )
    dag["report"] = report
    append_event(repo_root, mid, "REPORT", "STAGE_COMPLETED")
    append_event(repo_root, mid, "DONE", "STAGE_COMPLETED")
    _save_mission(state_dir, dag)

    return ToolResult(
        ok=True,
        data={
            "mission_id": mid,
            "size": size,
            "jarvis_calls": jarvis_calls,
            "total_nodes": len(dag["nodes"]),
            "selected_skills": dag.get("selected_skills", []),
            "verdict": "APPROVE",
            "report": report,
        },
    )
