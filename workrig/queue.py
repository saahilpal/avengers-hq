"""SQLite-backed task queue and checkpoints for resumable local runs."""

from __future__ import annotations

import json
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

from .blackboard import connect

QUEUE_SCHEMA = """
CREATE TABLE IF NOT EXISTS task_queue (
  task_id TEXT PRIMARY KEY, goal TEXT NOT NULL, status TEXT NOT NULL,
  payload TEXT NOT NULL DEFAULT '{}', checkpoint TEXT NOT NULL DEFAULT '{}',
  claimed_at REAL, updated_at REAL NOT NULL
)
"""


def _init(root: Path) -> None:
    with closing(connect(root)) as conn, conn:
        conn.execute(QUEUE_SCHEMA)


def enqueue(root: Path, goal: str, payload: dict[str, Any] | None = None) -> str:
    _init(root)
    task_id = f"task-{uuid.uuid4().hex[:10]}"
    now = time.time()
    with closing(connect(root)) as conn, conn:
        conn.execute(
            "INSERT INTO task_queue VALUES (?, ?, 'queued', ?, '{}', NULL, ?)",
            (task_id, goal, json.dumps(payload or {}), now),
        )
    return task_id


def claim(root: Path) -> dict[str, Any] | None:
    _init(root)
    conn = connect(root)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM task_queue WHERE status='queued' ORDER BY updated_at LIMIT 1"
        ).fetchone()
        if not row:
            conn.rollback()
            return None
        now = time.time()
        conn.execute(
            "UPDATE task_queue SET status='running', claimed_at=?, updated_at=? WHERE task_id=?",
            (now, now, row["task_id"]),
        )
        conn.commit()
        result = dict(row)
        result.update(
            status="running",
            claimed_at=now,
            payload=json.loads(row["payload"]),
            checkpoint=json.loads(row["checkpoint"]),
        )
        return result
    finally:
        conn.close()


def list_queue(root: Path, limit: int = 20) -> list[dict[str, Any]]:
    from .blackboard import _connect_ro

    conn = _connect_ro(root)
    if not conn:
        return []
    try:
        with closing(conn):
            rows = conn.execute(
                "SELECT task_id, goal, status, updated_at FROM task_queue ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]
    except Exception:  # noqa: BLE001
        return []


def checkpoint(root: Path, task_id: str, data: dict[str, Any]) -> bool:
    _init(root)
    with closing(connect(root)) as conn, conn:
        result = conn.execute(
            "UPDATE task_queue SET checkpoint=?, updated_at=? WHERE task_id=? AND status='running'",
            (json.dumps(data), time.time(), task_id),
        )
        return result.rowcount == 1


def finish(root: Path, task_id: str, status: str = "passed") -> bool:
    if status not in {"passed", "failed", "paused"}:
        raise ValueError(status)
    _init(root)
    with closing(connect(root)) as conn, conn:
        result = conn.execute(
            "UPDATE task_queue SET status=?, updated_at=? WHERE task_id=?",
            (status, time.time(), task_id),
        )
        return result.rowcount == 1
