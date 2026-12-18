"""workrig CLI: run, status (60-second briefing), rollback, resume, parallel, and lessons."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .agents import get_agent, load_agents
from .blackboard import get_run_briefing, list_events
from .conductor import plan_as_conductor, run_as_conductor
from .doctor import doctor
from .lessons import add_lesson, load_lessons, promote_lesson, prune_lessons
from .orchestrator import orchestrate_parallel, resume_paused_run
from .panel import serve_panel
from .setup_pack import install as install_setup
from .worktree import git, rollback_run


def _repo_root() -> Path:
    r = git(Path.cwd(), "rev-parse", "--show-toplevel")
    return (
        Path(r.stdout.strip()).resolve()
        if r.returncode == 0 and r.stdout.strip()
        else Path.cwd().resolve()
    )


def format_status_briefing(brief: dict | None) -> str:
    if not brief:
        return "No workrig runs recorded yet."
    run = brief["run"]
    subs = brief["subtasks"]
    sub = subs[-1] if subs else {}
    lines = [
        f"STATUS: {run['run_id']} | {run['status']} | mode={run['mode']} sandbox={run['sandbox']} | goal={run['goal'][:80]}",
        f"BLAST_RADIUS: worktree={sub.get('worktree_path', 'n/a')} | rollback=workrig rollback {run['run_id']}",
        f"VERIFY_OUTPUT:\n{sub.get('verify_stdout', '(none)')[:600]}",
        f"REJECTED_APPROACHES: {sub.get('rejected_approaches', '[]')}",
        f"SPEND_USD: ${run.get('spend_usd', 0.0):.4f}",
        f"EVENTS: {len(list_events(_repo_root(), run['run_id']))} lifecycle events (usage source recorded per attempt)",
        f"NEXT_DECISION: {run.get('next_decision', '')}",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="workrig",
        description="Lean deterministic-first multi-agent coding harness",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="Execute a goal in an isolated worktree")
    p_run.add_argument("goal", help="Plain-language goal")
    p_run.add_argument("--mode", choices=["auto", "heavy", "minimal"], default="auto")
    p_run.add_argument("--sandbox", choices=["seatbelt", "microvm"], default="seatbelt")
    p_run.add_argument(
        "--cli", choices=["auto", "agy", "claude", "codex"], default="auto"
    )
    p_run.add_argument(
        "--review", action="store_true", help="Force R=1 cross-model diff review"
    )
    p_run.add_argument(
        "--unattended", action="store_true", help="Keep macOS awake with caffeinate -i"
    )
    p_run.add_argument(
        "--agent", default="auto", help="Specialized sub-agent name or 'auto'"
    )
    p_run.add_argument(
        "--no-internet",
        action="store_true",
        help="Disable internet access for this sub-agent run",
    )
    p_run.add_argument("--json", action="store_true", help="Print the internal result instead of the Conductor reply")
    p_run.add_argument("--plan-only", action="store_true", help="Show the refined plan without executing")

    p_st = sub.add_parser("status", help="Print 60-second briefing")
    p_st.add_argument("run_id", nargs="?", default=None)

    p_rb = sub.add_parser(
        "rollback", help="Restore git state, remove worktrees, kill process tree"
    )
    p_rb.add_argument("run_id")

    p_res = sub.add_parser(
        "resume", help="Approve and resume a PAUSED run using a single-use receipt"
    )
    p_res.add_argument("run_id")
    p_res.add_argument("--receipt", required=True)

    p_par = sub.add_parser(
        "parallel", help="Run disjoint subtasks in parallel worktrees from JSON spec"
    )
    p_par.add_argument(
        "spec_json", help="Path to JSON array of {subtask_id, goal, owned_files}"
    )
    p_par.add_argument(
        "--cli", choices=["auto", "agy", "claude", "codex"], default="auto"
    )
    p_par.add_argument("--sandbox", choices=["seatbelt", "microvm"], default="seatbelt")

    p_les = sub.add_parser("lessons", help="Manage .workrig/lessons.jsonl")
    p_les.add_argument(
        "action", nargs="?", choices=["list", "add", "prune", "promote"], default="list"
    )
    p_les.add_argument("arg", nargs="?", default="")

    p_ag = sub.add_parser("agents", help="List specialized sub-agents")
    p_ag.add_argument("action", nargs="?", choices=["list", "info"], default="list")
    p_ag.add_argument("name", nargs="?", default="")

    p_init = sub.add_parser("init", help="Install a versioned personal setup pack")
    p_init.add_argument("--profile", choices=["minimal", "full", "security"], default="minimal")

    p_panel = sub.add_parser("panel", help="Serve the read-only war-room dashboard")
    p_panel.add_argument("run_id", nargs="?", default=None)
    p_panel.add_argument("--port", type=int, default=8765)

    sub.add_parser("doctor", help="Check configured provider CLIs with bounded pings")

    ns = ap.parse_args(argv)
    root = _repo_root()

    if ns.cmd == "run":
        if ns.plan_only:
            plan = plan_as_conductor(root, ns.goal, review=ns.review)
            print(f"PLAN: {plan['goal']}\nSQUAD: {', '.join(plan['squad'])}\nESTIMATED_COST: ${plan['estimated_usd']:.4f}\nAMPLIFIED: {'yes' if not plan['amplified_spec']['skipped'] else 'skipped'}")
            return 0
        res = run_as_conductor(
            root,
            ns.goal,
            mode=ns.mode,
            sandbox=ns.sandbox,
            cli=ns.cli,
            review=ns.review,
            unattended=ns.unattended,
            agent=ns.agent,
            internet=False if ns.no_internet else None,
        )
        print(json.dumps(res, indent=2) if ns.json else res["conductor_reply"])
        return 0 if res.get("status") == "PASSED" else 1

    if ns.cmd == "status":
        print(format_status_briefing(get_run_briefing(root, ns.run_id)))
        return 0

    if ns.cmd == "rollback":
        res = rollback_run(root, ns.run_id)
        print(json.dumps(res, indent=2))
        return 0

    if ns.cmd == "resume":
        res = resume_paused_run(root, ns.run_id, ns.receipt)
        print(json.dumps(res, indent=2))
        return 0 if res.get("status") == "PASSED" else 1

    if ns.cmd == "parallel":
        specs = json.loads(Path(ns.spec_json).read_text(encoding="utf-8"))
        res = orchestrate_parallel(root, specs, sandbox=ns.sandbox, cli=ns.cli)
        print(json.dumps(res, indent=2))
        return 0 if res.get("status") == "PASSED" else 1

    if ns.cmd == "lessons":
        if ns.action == "list":
            print(json.dumps(load_lessons(root), indent=2))
        elif ns.action == "add":
            if not ns.arg:
                print("Usage: workrig lessons add <text>", file=sys.stderr)
                return 1
            print(json.dumps(add_lesson(root, ns.arg, origin="manual"), indent=2))
        elif ns.action == "prune":
            print(json.dumps({"pruned": prune_lessons(root)}))
        elif ns.action == "promote":
            if not ns.arg:
                print("Usage: workrig lessons promote <id>", file=sys.stderr)
                return 1
            print(json.dumps({"promoted": promote_lesson(root, ns.arg)}))
        return 0

    if ns.cmd == "agents":
        if ns.action == "list":
            ags = load_agents(root)
            out = [
                {
                    "name": a.name,
                    "role": a.role,
                    "tier": a.preferred_tier,
                    "internet": a.internet_access,
                    "skills": list(a.skills),
                }
                for a in ags.values()
            ]
            print(json.dumps(out, indent=2))
        elif ns.action == "info":
            ag = get_agent(root, ns.name)
            if not ag:
                print(f"Unknown agent: {ns.name}", file=sys.stderr)
                return 1
            print(
                json.dumps(
                    {
                        "name": ag.name,
                        "role": ag.role,
                        "domain": ag.domain,
                        "preferred_tier": ag.preferred_tier,
                        "internet_access": ag.internet_access,
                        "skills": list(ag.skills),
                        "system_prompt": ag.system_prompt,
                    },
                    indent=2,
                )
            )
        return 0

    if ns.cmd == "init":
        target = install_setup(root, ns.profile)
        print(f"Conductor: installed {ns.profile} setup at {target}")
        return 0

    if ns.cmd == "panel":
        brief = get_run_briefing(root, ns.run_id)
        if not brief:
            print("Conductor: no run exists yet; run a task first.", file=sys.stderr)
            return 1
        serve_panel(root, brief["run"]["run_id"], ns.port)
        return 0

    if ns.cmd == "doctor":
        print(json.dumps(doctor(root), indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
