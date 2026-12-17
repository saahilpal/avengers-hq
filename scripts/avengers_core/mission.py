"""Autonomous 8-step Team Mission Runner (`avengers run "<prompt>"` + `--resume`)."""

import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatch

from .board_cas import deliver_pending_mail, send_typed_message
from .contracts import HERO_REGISTRY, ToolResult, resolve_state_dir, validate_assignment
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
from .router import classify_mission, record_router_outcome
from .skills_mgr import _discover_hq_skills, search_skills
from .swarm import merge_worker, spawn_worker

HERO_PATHS = {slug: info["path"] for slug, info in HERO_REGISTRY.items()}


def _jarvis_assist(hq_root: str, prompt: str) -> tuple[bool, str]:
    r = subprocess.run(
        [
            sys.executable,
            os.path.join(hq_root, "scripts/jarvis-lite.py"),
            "--model",
            "qwen2.5:3b",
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
    return classify_mission(prompt, tier=tier)["size"]


def compile_context_capsule(
    repo_root: str,
    hq_root: str,
    mission_id: str,
    node: dict,
    upstream_notes: str = "",
) -> str:
    """Token-budgeted Context Capsule: explicit contract headers, upstream notes, matched skills, FTS5 memories."""
    state_dir = resolve_state_dir(repo_root)
    cap_dir = os.path.join(state_dir, "capsules", mission_id)
    os.makedirs(cap_dir, exist_ok=True)
    cap_path = os.path.join(cap_dir, f"{node['id']}.md")

    hero = node["hero"]
    owned = ", ".join(node.get("owned_files", ["*"]))
    limits = json.dumps(node.get("limits", {"max_steps": 8, "timeout_s": 120}))
    hero_rel = HERO_PATHS.get(hero, ".agents/forge/agents/thor.md")
    hero_full = os.path.join(hq_root, hero_rel)
    parts = [
        f"# Context Capsule: {mission_id} / {node['id']} ({hero})",
        f"Owned files: {owned}",
        f"Limits: {limits}",
        f"Done check: {node.get('done_check', 'avengers verify')}",
        "",
    ]
    if os.path.exists(hero_full):
        with open(hero_full, encoding="utf-8") as f:
            parts.append(f.read()[:1200])

    if upstream_notes:
        parts.append(f"\n## Upstream Handoff Notes\n{upstream_notes[:1200]}")

    catalog = _discover_hq_skills(hq_root, repo_root=repo_root)
    for sname in node.get("skills", [])[:2]:
        sdir = catalog.get(sname)
        if sdir and os.path.exists(os.path.join(sdir, "SKILL.md")):
            with open(os.path.join(sdir, "SKILL.md"), encoding="utf-8") as f:
                parts.append(f"\n## Loaded Skill: {sname}\n" + f.read()[:1500])

    mem = memory_op(repo_root, "search", hero, content=node.get("goal", ""))
    entries = (mem.data or {}).get("entries", [])[:5]
    if not entries:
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


def resolve_runner(live_llm: bool = False) -> str | None:
    """Resolve a real execution runner: codex, claude, gemini, agy, or llm-loop."""
    env_r = os.environ.get("AVENGERS_RUNNER", "").strip().lower()
    if env_r == "llm-loop":
        return "llm-loop"
    if env_r in {"codex", "claude", "gemini", "agy"} and shutil.which(env_r):
        return env_r
    if live_llm:
        return "llm-loop"
    for cli in ("codex", "claude", "gemini", "agy"):
        if shutil.which(cli):
            return cli
    wire_cfg = os.path.expanduser("~/.config/avengers/wire.json")
    if os.path.isfile(wire_cfg):
        return "llm-loop"
    try:
        with urllib.request.urlopen(
            "http://127.0.0.1:11434/api/tags", timeout=0.5
        ) as resp:
            if resp.status == 200:
                return "llm-loop"
    except (OSError, urllib.error.URLError):
        pass
    return None


def _make_node(
    nid: str,
    hero: str,
    goal: str,
    why: str,
    context: str,
    skills: list[str],
    depends_on: list[str],
    cmd: str = "",
    max_steps: int = 8,
) -> dict:
    return {
        "id": nid,
        "hero": hero,
        "goal": goal,
        "why": why,
        "context": context,
        "owned_files": ["*"],
        "tools": ["git", "python3", "verify"],
        "skills": skills,
        "limits": {"max_steps": max_steps, "timeout_s": 120},
        "done_check": "avengers verify",
        "report_to": "cap",
        "cmd": cmd,
        "depends_on": depends_on,
        "status": "pending",
    }


def plan_mission_dag(
    repo_root: str,
    hq_root: str,
    prompt: str,
    mission_id: str | None = None,
    tier: str = "auto",
) -> dict:
    mid = mission_id or f"m-{uuid.uuid4().hex[:8]}"
    cls = classify_mission(prompt, tier=tier)
    size = cls["size"]
    srch = search_skills(repo_root, hq_root, prompt, hero="cap", top_k=3)
    picked_skills = (srch.data or {}).get("selected") or [
        "tdd-build",
        "python-craft",
    ]
    is_ui = cls["is_ui"]

    if size == "tiny":
        nodes = [
            _make_node(
                "n1",
                "thor",
                prompt,
                "Complete tiny task with verification",
                "Single-Hero tiny mission",
                picked_skills,
                [],
            )
        ]
    elif size == "medium":
        lead = "shuri" if is_ui else "stark"
        nodes = [
            _make_node(
                "n1",
                lead,
                f"Design scope & edge cases for: {prompt}",
                "Prevent rework",
                "Design plan",
                picked_skills,
                [],
                max_steps=4,
            ),
            _make_node(
                "n2",
                "thor",
                f"Implement & test: {prompt}",
                "Deliver verified code",
                "Worktree impl",
                picked_skills,
                ["n1"],
                max_steps=8,
            ),
        ]
    else:
        nodes = [
            _make_node(
                "n1",
                "fury",
                f"Lock frozen spec for: {prompt}",
                "Freeze acceptance criteria",
                "Product spec",
                picked_skills,
                [],
                max_steps=4,
            ),
            _make_node(
                "n2",
                "stark",
                f"Design architecture for: {prompt}",
                "Clean modular plan",
                "Architecture",
                picked_skills,
                ["n1"],
                max_steps=4,
            ),
            _make_node(
                "n3",
                "wanda" if is_ui else "loki",
                f"Check edge/a11y risks for: {prompt}",
                "Catch failures early",
                "Risk check",
                picked_skills,
                ["n1"],
                max_steps=4,
            ),
            _make_node(
                "n4",
                "thor",
                f"Implement & test: {prompt}",
                "Deliver verified code",
                "Worktree impl",
                picked_skills,
                ["n2", "n3"],
                max_steps=8,
            ),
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
    live_llm: bool = False,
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
    if "base_head" not in dag:
        dag["base_head"] = (
            safe_git_cmd(repo_root, "rev-parse", "HEAD").stdout.strip() or "HEAD"
        )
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

    # 3. KICKOFF MEETING (medium/large only, Wong scribes)
    if size in {"medium", "large"} and "KICKOFF_MEETING" not in completed_stages:
        ok_t, msg_t = validate_stage_transition(
            size, list(completed_stages), "KICKOFF_MEETING"
        )
        if not ok_t:
            return ToolResult(ok=False, error_code="STAGE_SKIPPED", data=msg_t)
        participants = sorted(
            {n["hero"] for n in dag["nodes"]} | {"cap", "daredevil", "wong"}
        )
        run_meeting(
            repo_root,
            mid,
            "kickoff",
            dag["prompt"],
            participants,
            chair="cap",
            scribe="wong",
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
        claims = []
        for u in research_urls or []:
            cr = crawl_and_cite(repo_root, u, hero="spiderman")
            if cr.ok:
                crawled.append(cr.data)
                first_word = next(
                    (w for w in cr.data.get("excerpt", "").split() if len(w) >= 5), ""
                )
                if first_word:
                    claims.append(
                        {"claim": f"Source {u} reachable", "url": u, "term": first_word}
                    )
        ver_r = doctor_strange_verify(claims, crawled)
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

    # 5. WORK (Parallel DAG waves + Contracts + Inbox Delivery + Pre-Merge Review)
    if "EXECUTING" not in completed_stages:
        ok_t, msg_t = validate_stage_transition(
            size, list(completed_stages), "EXECUTING"
        )
        if not ok_t:
            return ToolResult(ok=False, error_code="STAGE_SKIPPED", data=msg_t)

        pending = [
            n
            for n in dag["nodes"]
            if n["id"] not in completed_nodes
            and n.get("status") not in {"done", "NO_OP"}
        ]
        done_ids = {
            n["id"]
            for n in dag["nodes"]
            if n["id"] in completed_nodes or n.get("status") in {"done", "NO_OP"}
        }

        while pending:
            wave_base_head = (
                safe_git_cmd(repo_root, "rev-parse", "HEAD").stdout.strip() or "HEAD"
            )
            wave = [
                n
                for n in pending
                if all(d in done_ids for d in n.get("depends_on", []))
            ]
            if not wave:
                return ToolResult(
                    ok=False,
                    error_code="DAG_CYCLE_DETECTED",
                    data=[n["id"] for n in pending],
                )

            def _exec_node(
                node: dict, w_base: str = wave_base_head
            ) -> tuple[dict, ToolResult | None, dict | None]:
                cmd = (node_cmds or {}).get(node["id"], node.get("cmd", ""))
                if cmd == "NO_OP":
                    return node, None, {"special": "NO_OP"}
                if cmd == "BLOCKED":
                    return node, None, {"special": "BLOCKED"}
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
                    "report_to": node.get("report_to", "cap"),
                    "cmd": cmd,
                }
                node["capsule"] = compile_context_capsule(repo_root, hq_root, mid, node)
                if not cmd or (
                    live_llm
                    and node["id"] not in (node_cmds or {})
                    and node["hero"] in {"thor", "stark", "shuri"}
                ):
                    import shlex

                    runner = resolve_runner(live_llm=live_llm)
                    if not runner:
                        return (
                            node,
                            ToolResult(
                                ok=False,
                                error_code="NO_REAL_RUNNER_AVAILABLE",
                                data="No real runner (codex, claude, gemini, agy, or wired LLM) available.",
                            ),
                            None,
                        )
                    worker_mod = os.path.join(
                        hq_root, "scripts/avengers_core/worker_exec.py"
                    )
                    if not os.path.isfile(worker_mod):
                        return (
                            node,
                            ToolResult(
                                ok=False, error_code="WORKER_MISSING", data=worker_mod
                            ),
                            None,
                        )
                    allow_noop_flag = " --allow-noop" if node["hero"] != "thor" else ""
                    cmd = (
                        f"env PYTHONPATH={shlex.quote(os.path.join(hq_root, 'scripts'))} "
                        f"{shlex.quote(sys.executable)} -m avengers_core.worker_exec . "
                        f"{shlex.quote(node['capsule'])} {shlex.quote(node.get('goal', dag['prompt']))} "
                        f"{shlex.quote(runner)}{allow_noop_flag}"
                    )
                    assignment["cmd"] = cmd
                ok_c, errs = validate_assignment(assignment)
                if not ok_c:
                    return (
                        node,
                        ToolResult(
                            ok=False, error_code="CONTRACT_VALIDATION_FAILED", data=errs
                        ),
                        None,
                    )
                sp = spawn_worker(
                    repo_root, assignment["task_id"], cmd, assignment=assignment
                )
                if not sp.ok:
                    return (
                        node,
                        ToolResult(ok=False, error_code=sp.error_code, data=sp.data),
                        None,
                    )
                wt_dir = os.path.join(repo_root, ".worktrees", assignment["task_id"])
                rev_n = run_independent_review(
                    repo_root,
                    hq_root,
                    assignment["task_id"],
                    impl_hero=node["hero"],
                    reviewer_hero="daredevil",
                    target_dir=wt_dir,
                    write_globs=assignment["owned_files"],
                    base_ref=w_base,
                )
                if not rev_n.ok:
                    return node, rev_n, None
                return node, None, assignment

            with ThreadPoolExecutor(max_workers=min(3, len(wave))) as pool:
                wave_results = list(pool.map(_exec_node, wave))

            first_err = None
            for node, err_res, info in wave_results:
                if info and info.get("special") == "NO_OP":
                    node["status"] = "NO_OP"
                    done_ids.add(node["id"])
                    append_event(
                        repo_root,
                        mid,
                        "EXECUTING",
                        "NODE_COMPLETED",
                        node_id=node["id"],
                    )
                    _save_mission(state_dir, dag)
                    continue
                if info and info.get("special") == "BLOCKED":
                    node["status"] = "BLOCKED"
                    send_typed_message(
                        repo_root,
                        node["hero"],
                        "cap",
                        "blocker",
                        node["id"],
                        f"Node {node['id']} blocked.",
                        reply_needed=True,
                    )
                    deliver_pending_mail(repo_root)
                    _save_mission(state_dir, dag)
                    if first_err is None:
                        first_err = ToolResult(
                            ok=False,
                            error_code="SPEC_CONFLICT",
                            data={"mission_id": mid, "node": node["id"]},
                        )
                    continue
                if err_res is not None:
                    node["status"] = "failed"
                    _save_mission(state_dir, dag)
                    if first_err is None:
                        first_err = err_res
                    continue
                mg = merge_worker(
                    repo_root,
                    info["task_id"],
                    require_review=True,
                    allow_noop=(
                        node["id"] in (node_cmds or {}) or node["hero"] != "thor"
                    ),
                )
                if not mg.ok:
                    node["status"] = "failed"
                    _save_mission(state_dir, dag)
                    if first_err is None:
                        first_err = mg
                    continue
                send_typed_message(
                    repo_root,
                    node["hero"],
                    "cap",
                    "handoff",
                    node["id"],
                    f"Completed {node['id']}",
                    reply_needed=False,
                )
                deliver_pending_mail(repo_root)
                node["status"] = "done"
                done_ids.add(node["id"])
                append_event(
                    repo_root, mid, "EXECUTING", "NODE_COMPLETED", node_id=node["id"]
                )
                _save_mission(state_dir, dag)

            if first_err is not None:
                return first_err

            pending = [n for n in pending if n["id"] not in done_ids]

        append_event(repo_root, mid, "EXECUTING", "STAGE_COMPLETED")
        completed_stages.add("EXECUTING")
        _save_mission(state_dir, dag)

    # 6. FINAL INDEPENDENT REVIEW GATE
    if "REVIEW_GATE" not in completed_stages:
        ok_t, msg_t = validate_stage_transition(
            size, list(completed_stages), "REVIEW_GATE"
        )
        if not ok_t:
            return ToolResult(ok=False, error_code="STAGE_SKIPPED", data=msg_t)
        impl_hero = dag["nodes"][-1]["hero"]
        cls_info = classify_mission(dag["prompt"], tier=size)
        rev_hero = cls_info["reviewer_hero"]
        rev = run_independent_review(
            repo_root,
            hq_root,
            mid,
            impl_hero=impl_hero,
            reviewer_hero=rev_hero,
            base_ref=dag.get("base_head", "HEAD~1"),
        )
        dag["review"] = rev.data
        record_router_outcome(
            repo_root,
            dag.get("selected_skills", []),
            hero=impl_hero,
            domain="ui"
            if cls_info["is_ui"]
            else ("security" if cls_info["is_security"] else "general"),
            reward=1.0 if rev.ok else 0.0,
        )
        if not rev.ok:
            memory_op(
                repo_root,
                "add",
                impl_hero,
                f"What failed: {(rev.data or {}).get('blocking_issues')} -> Root cause: review veto -> Rule: verify before review",
                layer="Episodic",
            )
            _save_mission(state_dir, dag)
            return rev
        append_event(repo_root, mid, "REVIEW_GATE", "STAGE_COMPLETED", payload=rev.data)
        completed_stages.add("REVIEW_GATE")
        _save_mission(state_dir, dag)

    # 7. DEBRIEF & LOG (Vision logs, Xavier prunes memory)
    if "DEBRIEF" not in completed_stages:
        ok_t, msg_t = validate_stage_transition(size, list(completed_stages), "DEBRIEF")
        if not ok_t:
            return ToolResult(ok=False, error_code="STAGE_SKIPPED", data=msg_t)
        append_log_entry(
            repo_root,
            who="vision",
            task_id=mid,
            what_done=f"Mission ({size}): {dag['prompt'][:80]}",
            proof=", ".join(
                (dag.get("review") or {}).get("proof_checked", ["verified"])
            ),
            problems="none",
            next_step="Report to human boss",
        )
        memory_op(repo_root, "add", "cap", f"Mission {mid} ({size}) passed review.")
        for h in sorted({n["hero"] for n in dag["nodes"]} | {"cap"}):
            memory_op(repo_root, "prune", h)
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
