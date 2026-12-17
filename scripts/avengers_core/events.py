"""Append-only mission event log (`events.jsonl`) and crash-resumable state machine."""

import fcntl
import json
import os
import re
import time
import uuid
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


class CorruptEventLogError(RuntimeError):
    """Raised when a non-final line in events.jsonl is corrupted."""


def _fsync_dir(path: str) -> None:
    try:
        dfd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    except OSError:
        pass


def mission_dir(repo_root: str, mission_id: str) -> str:
    if not mission_id or not re.match(r"^[A-Za-z0-9._-]+$", mission_id):
        raise ValueError(f"Invalid mission_id: {mission_id!r}")
    state_dir = resolve_state_dir(repo_root)
    d = os.path.join(state_dir, "missions", mission_id)
    os.makedirs(d, exist_ok=True)
    return d


def events_path(repo_root: str, mission_id: str) -> str:
    return os.path.join(mission_dir(repo_root, mission_id), "events.jsonl")


def _load_locked(epath: str) -> list[dict[str, Any]]:
    if not os.path.exists(epath):
        return []
    with open(epath, "rb") as f:
        raw_lines = f.read().splitlines(keepends=True)
    out: list[dict[str, Any]] = []
    valid_bytes = 0
    for idx, bline in enumerate(raw_lines):
        s = bline.decode("utf-8", errors="replace").strip()
        if not s:
            valid_bytes += len(bline)
            continue
        try:
            out.append(json.loads(s))
            valid_bytes += len(bline)
        except json.JSONDecodeError as exc:
            if idx == len(raw_lines) - 1:
                # Torn final EOF line from mid-write crash: truncate cleanly back to last valid newline
                with open(epath, "r+b") as tf:
                    tf.truncate(valid_bytes)
                    tf.flush()
                    os.fsync(tf.fileno())
                _fsync_dir(os.path.dirname(epath))
                break
            raise CorruptEventLogError(
                f"Corrupt non-final event line {idx + 1} in {epath}: {exc}"
            ) from exc
    return out


def append_event(
    repo_root: str,
    mission_id: str,
    stage: str,
    event: str,
    node_id: str | None = None,
    payload: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    mdir = mission_dir(repo_root, mission_id)
    epath = os.path.join(mdir, "events.jsonl")
    lpath = os.path.join(mdir, ".events.lock")
    with open(lpath, "a+", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        existing = _load_locked(epath)
        if idempotency_key:
            for rec in existing:
                if rec.get("idempotency_key") == idempotency_key:
                    return rec
        seq = (existing[-1].get("seq", len(existing)) + 1) if existing else 1
        rec = {
            "schema_version": 2,
            "event_id": uuid.uuid4().hex,
            "idempotency_key": idempotency_key,
            "ts": round(time.time(), 3),
            "ts_ns": time.time_ns(),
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
        _fsync_dir(mdir)
    return rec


def load_events(repo_root: str, mission_id: str) -> list[dict[str, Any]]:
    mdir = mission_dir(repo_root, mission_id)
    epath = os.path.join(mdir, "events.jsonl")
    lpath = os.path.join(mdir, ".events.lock")
    with open(lpath, "a+", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        return _load_locked(epath)


def validate_stage_transition(
    size: str, completed_stages: list[str], next_stage: str
) -> tuple[bool, str]:
    order = REQUIRED_STAGES_BY_SIZE.get(size, REQUIRED_STAGES_BY_SIZE["medium"])
    if next_stage not in order:
        return False, f"Unknown stage '{next_stage}' for size '{size}'"
    if next_stage in completed_stages:
        return False, f"Stage '{next_stage}' already completed (no re-entry)"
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
    artifacts: dict[str, Any] = {}
    for e in evts:
        st = e.get("stage", "")
        ev = e.get("event", "")
        nid = e.get("node_id")
        pl = e.get("payload") or {}
        if st:
            current_stage = st
        if ev == "STAGE_COMPLETED" and st and st not in completed_stages:
            completed_stages.append(st)
            if pl:
                artifacts[st] = pl
        if st in {"INTAKE", "SIZED"} and pl.get("size"):
            size = pl["size"]
        if ev == "NODE_COMPLETED" and nid and nid not in completed_nodes:
            completed_nodes.append(nid)
    return {
        "mission_id": mission_id,
        "size": size,
        "current_stage": current_stage,
        "completed_stages": completed_stages,
        "completed_nodes": completed_nodes,
        "artifacts": artifacts,
        "event_count": len(evts),
    }
