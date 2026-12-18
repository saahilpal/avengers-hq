"""workrig CLI: run, status, rollback, resume, parallel, lessons, agents, doctor, eval, queue."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from .agents import get_agent, load_agents
from .blackboard import count_runs, get_run_briefing, list_events
from .evals import run_eval_suite
from .lessons import add_lesson, load_lessons, promote_lesson, prune_lessons
from .ollama import list_models as list_ollama_models
from .orchestrator import (
    audit_skills,
    orchestrate_parallel,
    orchestrate_run,
    resume_paused_run,
)
from .queue import checkpoint as queue_checkpoint
from .queue import claim as queue_claim
from .queue import enqueue as queue_enqueue
from .queue import finish as queue_finish
from .queue import list_queue
from .skill_audit import audit_skills as audit_skill_supply_chain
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
    run, subs = brief["run"], brief["subtasks"]
    sub = subs[-1] if subs else {}
    return "\n".join(
        [
            f"STATUS: {run['run_id']} | {run['status']} | mode={run['mode']} sandbox={run['sandbox']} | goal={run['goal'][:80]}",
            f"BLAST_RADIUS: worktree={sub.get('worktree_path', 'n/a')} | rollback=workrig rollback {run['run_id']}",
            f"VERIFY_OUTPUT:\n{sub.get('verify_stdout', '(none)')[:600]}",
            f"REJECTED_APPROACHES: {sub.get('rejected_approaches', '[]')}",
            f"SPEND_USD: ${run.get('spend_usd', 0.0):.4f}",
            f"EVENTS: {len(list_events(_repo_root(), run['run_id']))} lifecycle events (usage source recorded per attempt)",
            f"NEXT_DECISION: {run.get('next_decision', '')}",
        ]
    )


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="workrig",
        description="Lean deterministic-first multi-agent coding harness",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    clis = ["auto", "agy", "claude", "codex", "ollama"]

    p_run = sub.add_parser("run", help="Execute a goal in an isolated worktree")
    p_run.add_argument("goal")
    p_run.add_argument("--mode", choices=["auto", "heavy", "minimal"], default="auto")
    p_run.add_argument("--sandbox", choices=["seatbelt", "microvm"], default="seatbelt")
    p_run.add_argument("--cli", choices=clis, default="auto")
    p_run.add_argument("--review", action="store_true")
    p_run.add_argument("--unattended", action="store_true")
    p_run.add_argument("--agent", default="auto")
    p_run.add_argument("--no-internet", action="store_true")

    sub.add_parser("status", help="Print 60-second briefing").add_argument(
        "run_id", nargs="?", default=None
    )
    sub.add_parser(
        "rollback", help="Restore git state and remove worktrees"
    ).add_argument("run_id")
    p_res = sub.add_parser(
        "resume", help="Resume a PAUSED run with a single-use receipt"
    )
    p_res.add_argument("run_id")
    p_res.add_argument("--receipt", required=True)

    p_par = sub.add_parser(
        "parallel", help="Run disjoint subtasks in parallel worktrees"
    )
    p_par.add_argument("spec_json")
    p_par.add_argument("--cli", choices=clis, default="auto")
    p_par.add_argument("--sandbox", choices=["seatbelt", "microvm"], default="seatbelt")

    p_les = sub.add_parser("lessons", help="Manage .workrig/lessons.jsonl")
    p_les.add_argument(
        "action", nargs="?", choices=["list", "add", "prune", "promote"], default="list"
    )
    p_les.add_argument("arg", nargs="?", default="")

    p_ag = sub.add_parser("agents", help="List or inspect specialized sub-agents")
    p_ag.add_argument("action", nargs="?", choices=["list", "info"], default="list")
    p_ag.add_argument("name", nargs="?", default="")

    sub.add_parser("doctor", help="Check CLIs, Ollama, skills, and DB health")
    p_ev = sub.add_parser("eval", help="Run versioned eval corpus in isolated repos")
    p_ev.add_argument("--cli", choices=clis, default="auto")
    p_ev.add_argument("--category", default="")
    p_ev.add_argument("--limit", type=int, default=5)
    p_ev.add_argument("--dry-run", action="store_true")

    p_q = sub.add_parser("queue", help="Manage SQLite durable task queue")
    p_q.add_argument(
        "action", nargs="?", choices=["list", "enqueue", "run-next"], default="list"
    )
    p_q.add_argument("goal", nargs="?", default="")
    p_q.add_argument("--cli", choices=clis, default="auto")
    return ap


def _cmd_lessons(root: Path, ns: Any) -> int:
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


def _cmd_agents(root: Path, ns: Any) -> int:
    if ns.action == "list":
        out = [
            {
                "name": a.name,
                "role": a.role,
                "tier": a.preferred_tier,
                "internet": a.internet_access,
                "skills": list(a.skills),
            }
            for a in load_agents(root).values()
        ]
        print(json.dumps(out, indent=2))
        return 0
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


def _cmd_doctor(root: Path) -> int:
    ollama_models = list_ollama_models()
    runs_count = count_runs(root)
    report = {
        "tools": {
            t: bool(shutil.which(t))
            for t in ("git", "python3", "ruff", "rg", "agy", "codex", "claude")
        },
        "ollama": {"reachable": bool(ollama_models), "models": ollama_models},
        "skills": {
            "line_or_frontmatter_issues": audit_skills(),
            "supply_chain_flags": [
                s.name
                for s in audit_skill_supply_chain(root)
                if s.duplicate or s.secret_access
            ],
        },
        "blackboard_runs": runs_count,
    }
    print(json.dumps(report, indent=2))
    return 0


def _cmd_queue(root: Path, ns: Any) -> int:
    if ns.action == "list":
        print(json.dumps(list_queue(root), indent=2))
        return 0
    if ns.action == "enqueue":
        if not ns.goal:
            print("Usage: workrig queue enqueue <goal>", file=sys.stderr)
            return 1
        print(
            json.dumps(
                {"task_id": queue_enqueue(root, ns.goal, {"cli": ns.cli})}, indent=2
            )
        )
        return 0
    item = queue_claim(root)
    if not item:
        print(json.dumps({"status": "EMPTY"}))
        return 0
    res = orchestrate_run(
        root, item["goal"], cli=str(item["payload"].get("cli") or ns.cli)
    )
    queue_checkpoint(
        root,
        item["task_id"],
        {"status": res.get("status"), "run_id": res.get("run_id")},
    )
    queue_finish(
        root, item["task_id"], "passed" if res.get("status") == "PASSED" else "failed"
    )
    print(json.dumps({"task_id": item["task_id"], "run": res}, indent=2))
    return 0 if res.get("status") == "PASSED" else 1


def main(argv: list[str] | None = None) -> int:
    ns = _build_parser().parse_args(argv)
    root = _repo_root()
    if ns.cmd == "run":
        res = orchestrate_run(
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
        print(json.dumps(res, indent=2))
        return 0 if res.get("status") == "PASSED" else 1
    if ns.cmd == "status":
        print(format_status_briefing(get_run_briefing(root, ns.run_id)))
        return 0
    if ns.cmd == "rollback":
        try:
            print(json.dumps(rollback_run(root, ns.run_id), indent=2))
            return 0
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}), file=sys.stderr)
            return 1
    if ns.cmd == "resume":
        res = resume_paused_run(root, ns.run_id, ns.receipt)
        print(json.dumps(res, indent=2))
        return 0 if res.get("status") == "PASSED" else 1
    if ns.cmd == "parallel":
        try:
            specs = json.loads(Path(ns.spec_json).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(json.dumps({"error": str(exc)}), file=sys.stderr)
            return 1
        res = orchestrate_parallel(root, specs, sandbox=ns.sandbox, cli=ns.cli)
        print(json.dumps(res, indent=2))
        return 0 if res.get("status") == "PASSED" else 1
    if ns.cmd == "lessons":
        return _cmd_lessons(root, ns)
    if ns.cmd == "agents":
        return _cmd_agents(root, ns)
    if ns.cmd == "doctor":
        return _cmd_doctor(root)
    if ns.cmd == "eval":
        res = run_eval_suite(
            cli=ns.cli, category=ns.category, limit=ns.limit, dry_run=ns.dry_run
        )
        print(json.dumps(res, indent=2))
        if res.get("total", 0) == 0:
            return 1
        return (
            0
            if res.get("dry_run") or res.get("passed", 0) == res.get("total", 0)
            else 1
        )
    if ns.cmd == "queue":
        return _cmd_queue(root, ns)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
