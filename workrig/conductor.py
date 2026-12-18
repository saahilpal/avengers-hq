"""Conductor-facing orchestration: amplify, squad selection, handoffs, and concise replies."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .orchestrator import orchestrate_run
from .queue import checkpoint, enqueue, finish
from .runner import load_routes
from .warroom import WarRoom

AMPLIFICATION_VERSION = "1"


def is_trivial(goal: str) -> bool:
    words = re.findall(r"[a-z0-9]+", goal.lower())
    return len(words) <= 16 and not any(word in words for word in ("security", "deploy", "migrate", "research", "parallel", "production"))


def amplify_goal(goal: str) -> dict[str, Any]:
    trivial = is_trivial(goal)
    return {
        "version": AMPLIFICATION_VERSION,
        "original": goal,
        "refined_goal": goal.strip(),
        "assumptions": [] if trivial else ["Changes stay inside the isolated worktree."],
        "edge_cases": [] if trivial else ["Existing tests remain protected.", "No secrets enter prompts or logs."],
        "failure_modes": [] if trivial else ["verification failure", "policy denial", "timeout"],
        "risks": [] if trivial else ["scope drift", "unbounded tool access"],
        "acceptance_tests": ["ruff check .", "python3 -m unittest discover -s tests"],
        "out_of_scope": ["production deployment", "force-push", "secret access"],
        "skipped": trivial,
    }


def plan_squads(spec: dict[str, Any], *, review: bool = False) -> list[str]:
    goal = str(spec["original"]).lower()
    roles: list[str] = []
    if any(word in goal for word in ("research", "compare", "landscape")):
        roles.append("researcher")
    if any(word in goal for word in ("security", "auth", "secret", "sandbox")):
        roles.append("security")
    roles.append("executor")
    if review or len(spec.get("risks", [])) > 1:
        roles.append("reviewer")
    return list(dict.fromkeys(roles))[:4]


def role_skills(root: Path, role: str) -> list[str]:
    path = root / "agents" / f"{role}.md"
    if not path.is_file():
        return []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("skills:"):
            value = line.split(":", 1)[1].strip().strip("[]")
            return [item.strip() for item in value.split(",") if item.strip()][:3]
    return []


def conductor_reply(result: dict[str, Any]) -> str:
    status = result.get("status", "UNKNOWN")
    lines = [f"{status}: {result.get('goal', result.get('agent', 'task'))}"]
    if result.get("verify"):
        lines.append("Verification: passed" if "rc=0" in result["verify"] else "Verification: failed")
    if result.get("model_exit_warning"):
        lines.append("Model transport warned, but the bounded diff passed verification.")
    if result.get("next_decision"):
        lines.append(str(result["next_decision"]))
    return "\n".join(lines[:5])


def run_as_conductor(root: Path, goal: str, **kwargs: Any) -> dict[str, Any]:
    plan = plan_as_conductor(root, goal, review=bool(kwargs.get("review")))
    spec, squad = plan["amplified_spec"], plan["squad"]
    task_id = enqueue(root, spec["refined_goal"], {"squad": squad})
    checkpoint(root, task_id, {"phase": "conductor", "squad": squad})
    result = orchestrate_run(root, spec["refined_goal"], **kwargs)
    finish(root, task_id, "passed" if result.get("status") == "PASSED" else "failed")
    room = WarRoom(root, result["run_id"])
    spec_id = room.artifact("spec", "conductor", spec)
    room.artifact("squad_plan", "conductor", {"roles": squad})
    loaded = {role: role_skills(root, role) for role in squad}
    room.artifact("skills_loaded", "conductor", {"skills": loaded, "max_per_role": 3})
    room.handoff("conductor", squad[0], spec["refined_goal"], [spec_id], [], "; ".join(spec["acceptance_tests"]), "run budget")
    room.decision("conductor", "squad selection", ",".join(squad), {"trivial": spec["skipped"], "risks": spec["risks"]})
    result["goal"] = goal
    result["squad"] = squad
    result["amplified_spec"] = spec
    room.artifact("skills_unloaded", "conductor", {"skills": loaded})
    result["conductor_reply"] = conductor_reply(result)
    return result


def plan_as_conductor(root: Path, goal: str, *, review: bool = False) -> dict[str, Any]:
    spec = amplify_goal(goal)
    squad = plan_squads(spec, review=review)
    rates = load_routes(root).get("tiers", {})
    estimated_cost = sum(float(rates.get("fast", {}).get("usd_per_1k_tokens", 0.005)) for _ in squad)
    return {"goal": goal, "amplified_spec": spec, "squad": squad, "estimated_usd": round(estimated_cost, 6)}


def resolve_conflict(room: WarRoom, files: list[str], evidence: dict[str, Any]) -> str:
    """Record the single Conductor tie-break for overlapping ownership."""
    room.message("executor-a", "conductor", "flag_risk", {"files": files, "evidence": evidence})
    room.message("executor-b", "conductor", "request_review", {"files": files, "evidence": evidence})
    return room.decision("conductor", "overlapping file ownership", "reject-overlap-and-rebase", {"files": files, "evidence": evidence})

