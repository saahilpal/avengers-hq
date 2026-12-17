"""2-round chaired meetings (`meetings.py`) with structured minutes and owner assignments."""

import fcntl
import os
from datetime import UTC, datetime
from typing import Any

from .contracts import ToolResult, resolve_state_dir
from .events import append_event


def append_log_entry(
    repo_root: str,
    who: str,
    task_id: str,
    what_done: str,
    proof: str,
    problems: str = "none",
    next_step: str = "none",
) -> None:
    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    log_path = os.path.join(state_dir, "log.md")
    lock_path = os.path.join(state_dir, ".log.lock")
    ts = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    entry = (
        f"\n## [{ts}] {who} | {task_id}\n"
        f"- **Done:** {what_done}\n"
        f"- **Proof:** {proof}\n"
        f"- **Problems:** {problems}\n"
        f"- **Next:** {next_step}\n"
    )
    with open(lock_path, "w", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(entry)
            f.flush()
            os.fsync(f.fileno())


def run_meeting(
    repo_root: str,
    mission_id: str,
    kind: str,
    agenda: str,
    participants: list[str],
    positions: list[dict[str, Any]] | None = None,
    chair: str = "fury",
    scribe: str = "wong",
    max_rounds: int = 2,
) -> ToolResult:
    """Run a 1-agenda, <=2-round chaired meeting and record minutes + owners + next actions."""
    if max_rounds > 2 or max_rounds < 1:
        return ToolResult(
            ok=False,
            error_code="MAX_ROUNDS_EXCEEDED",
            data="Meetings are capped at 2 rounds max before Fury decides.",
        )
    if not agenda.strip() or not participants:
        return ToolResult(
            ok=False,
            error_code="INVALID_MEETING",
            data="Meeting requires non-empty agenda and participants.",
        )

    round1 = positions or [
        {
            "hero": h,
            "stance": "proceed_with_checks",
            "risk": f"{h}: verify scope and done_check before merge",
            "owner_suggestion": h,
        }
        for h in participants
    ]
    disagreements = [p for p in round1 if p.get("stance") == "disagree"]
    rounds_used = 1
    round2 = []
    if disagreements and max_rounds == 2:
        rounds_used = 2
        round2 = [
            {
                "hero": d["hero"],
                "resolution": f"Chair ({chair}) ruled: address risk '{d.get('risk', '')}' before review gate.",
            }
            for d in disagreements
        ]

    owners = {f"work-{i + 1}": h for i, h in enumerate(participants)}
    decision = f"{chair} decided: proceed with {kind} agenda '{agenda[:80]}' under owners {owners}."
    next_actions = [f"{h}: execute owned scope and report proof" for h in participants]

    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    mpath = os.path.join(state_dir, "meeting.md")
    lock_path = os.path.join(state_dir, ".meeting.lock")
    ts = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"\n## [{ts}] {kind.upper()} — {mission_id} (Chair: {chair}, Scribe: {scribe}, Rounds: {rounds_used})",
        f"- **Agenda:** {agenda}",
        f"- **Participants:** {', '.join(participants)}",
        "- **Round 1 Positions:**",
        *[
            f"  - `{p['hero']}` ({p.get('stance', 'ok')}): {p.get('risk', 'none')}"
            for p in round1
        ],
    ]
    if round2:
        lines.append("- **Round 2 Resolution:**")
        lines.extend(f"  - `{r['hero']}`: {r['resolution']}" for r in round2)
    lines.extend(
        [
            f"- **Decision:** {decision}",
            f"- **Owners:** {owners}",
            f"- **Next Actions:** {'; '.join(next_actions)}",
        ]
    )
    with open(lock_path, "w", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        with open(mpath, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
            f.flush()
            os.fsync(f.fileno())

    append_log_entry(
        repo_root,
        who=scribe,
        task_id=mission_id,
        what_done=f"{kind} meeting ({rounds_used} rounds, chair={chair})",
        proof=f"{mpath}",
        problems="; ".join(d.get("risk", "") for d in disagreements) or "none",
        next_step="; ".join(next_actions[:2]),
    )
    append_event(
        repo_root,
        mission_id,
        "KICKOFF_MEETING" if kind == "kickoff" else "DEBRIEF",
        "MEETING_CLOSED",
        payload={"rounds": rounds_used, "decision": decision, "owners": owners},
    )
    return ToolResult(
        ok=True,
        data={
            "mission_id": mission_id,
            "kind": kind,
            "rounds": rounds_used,
            "decision": decision,
            "owners": owners,
            "next_actions": next_actions,
        },
    )
