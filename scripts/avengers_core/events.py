"""Append-only mission event log (`events.jsonl`) and crash-resumable state machine."""

import fcntl
import json
import os
import re
import time
from typing import Any

from .contracts import resolve_state_dir

REQUIRED_STAGES_BY_SIZE = {
    "tiny": (
        "INTAKE",
        "SIZED",
        "EXECUTING",
        "REVIEW_GATE",
        "DEBRIEF",
        "REPORT",
        "DONE",
    ),
    "medium": (
        "INTAKE",
        "SIZED",
        "KICKOFF_MEETING",
        "RESEARCH",
        "EXECUTING",
        "REVIEW_GATE",
        "DEBRIEF",
        "REPORT",
        "DONE",
    ),
    "large": (
        "INTAKE",
        "SIZED",
        "KICKOFF_MEETING",
        "RESEARCH",
        "EXECUTING",
        "REVIEW_GATE",
        "DEBRIEF",
        "REPORT",
        "DONE",
    ),
}


def mission_dir(repo_root: str, mission_id: str) -> str:
    if not mission_id or not re.match(r"^[A-Za-z0-9._-]+$", mission_id):
        raise ValueError(f"Invalid mission_id: {mission_id!r}")
    state_dir = resolve_state_dir(repo_root)
    d = os.path.join(state_dir, "missions", mission_id)
    os.makedirs(d, exist_ok=True)
    return d


def events_path(repo_root: str, mission_id: str) -> str:
    return os.path.join(mission_dir(repo_root, mission_id), "events.jsonl")


def append_event(
    repo_root: str,
    mission_id: str,
    stage: str,
    event: str,
    node_id: str | None = None,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    mdir = mission_dir(repo_root, mission_id)
    epath = os.path.join(mdir, "events.jsonl")
    lpath = os.path.join(mdir, ".events.lock")
    with open(lpath, "w", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        seq = 1
        if os.path.exists(epath):
            with open(epath, encoding="utf-8") as ef:
                seq = sum(1 for ln in ef if ln.strip()) + 1
        rec = {
            "ts": round(time.time(), 3),
            "mission_id": mission_id,
            "seq": seq,
            "stage": stage,
            "node_id": node_id,
            "event": event,
            "payload": payload or {},
        }
        with open(epath, "a", encoding="utf-8") as ef:
            ef.write(json.dumps(rec, ensure_ascii=False) + "\n")
            ef.flush()
            os.fsync(ef.fileno())
    return rec


def load_events(repo_root: str, mission_id: str) -> list[dict[str, Any]]:
    epath = events_path(repo_root, mission_id)
    if not os.path.exists(epath):
        return []
    out = []
    with open(epath, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return out


def validate_stage_transition(
    size: str, completed_stages: list[str], next_stage: str
) -> tuple[bool, str]:
    order = REQUIRED_STAGES_BY_SIZE.get(size, REQUIRED_STAGES_BY_SIZE["medium"])
    if next_stage not in order:
        return False, f"Unknown stage '{next_stage}' for size '{size}'"
    idx = order.index(next_stage)
    for req in order[:idx]:
        if req not in completed_stages:
            return False, f"Cannot enter '{next_stage}' before '{req}' completes"
    return True, "ok"


def reconstruct_mission_state(repo_root: str, mission_id: str) -> dict[str, Any]:
    evts = load_events(repo_root, mission_id)
    completed_stages: list[str] = []
    completed_nodes: list[str] = []
    current_stage = "INIT"
    size = "medium"
    for e in evts:
        st = e.get("stage", "")
        ev = e.get("event", "")
        nid = e.get("node_id")
        pl = e.get("payload") or {}
        if st:
            current_stage = st
        if ev == "STAGE_COMPLETED" and st and st not in completed_stages:
            completed_stages.append(st)
        if st == "SIZED" and pl.get("size"):
            size = pl["size"]
        if ev == "NODE_COMPLETED" and nid and nid not in completed_nodes:
            completed_nodes.append(nid)
    return {
        "mission_id": mission_id,
        "size": size,
        "current_stage": current_stage,
        "completed_stages": completed_stages,
        "completed_nodes": completed_nodes,
        "event_count": len(evts),
    }
