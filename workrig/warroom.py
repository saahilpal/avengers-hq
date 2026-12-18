"""Shared SQLite war room: artifacts, handoffs, decisions, messages, and approvals."""

from __future__ import annotations

import json
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

from .blackboard import connect

WAR_ROOM_SCHEMA = """
CREATE TABLE IF NOT EXISTS artifacts (
  artifact_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, kind TEXT NOT NULL,
  producer TEXT NOT NULL, body TEXT NOT NULL, created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS handoffs (
  handoff_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, sender TEXT NOT NULL,
  receiver TEXT NOT NULL, goal TEXT NOT NULL, artifacts TEXT NOT NULL,
  open_questions TEXT NOT NULL, acceptance TEXT NOT NULL, budget_left TEXT NOT NULL,
  status TEXT NOT NULL, created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS decisions (
  decision_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, actor TEXT NOT NULL,
  question TEXT NOT NULL, choice TEXT NOT NULL, evidence TEXT NOT NULL,
  created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_messages (
  message_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, sender TEXT NOT NULL,
  recipient TEXT NOT NULL, kind TEXT NOT NULL, body TEXT NOT NULL, created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS approvals (
  approval_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, action TEXT NOT NULL,
  reason TEXT NOT NULL, status TEXT NOT NULL, created_at REAL NOT NULL
);
"""


class WarRoom:
    def __init__(self, root: Path, run_id: str) -> None:
        self.root, self.run_id = root, run_id
        with closing(connect(root)) as conn, conn:
            conn.executescript(WAR_ROOM_SCHEMA)

    def artifact(self, kind: str, producer: str, body: dict[str, Any] | str) -> str:
        artifact_id = f"artifact-{uuid.uuid4().hex[:10]}"
        value = body if isinstance(body, str) else json.dumps(body, sort_keys=True)
        with closing(connect(self.root)) as conn, conn:
            conn.execute(
                "INSERT INTO artifacts VALUES (?, ?, ?, ?, ?, ?)",
                (artifact_id, self.run_id, kind, producer, value, time.time()),
            )
        return artifact_id

    def handoff(
        self,
        sender: str,
        receiver: str,
        goal: str,
        artifacts: list[str],
        open_questions: list[str],
        acceptance: str,
        budget_left: str,
    ) -> str:
        handoff_id = f"handoff-{uuid.uuid4().hex[:10]}"
        with closing(connect(self.root)) as conn, conn:
            conn.execute(
                "INSERT INTO handoffs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', ?)",
                (
                    handoff_id,
                    self.run_id,
                    sender,
                    receiver,
                    goal,
                    json.dumps(artifacts),
                    json.dumps(open_questions),
                    acceptance,
                    budget_left,
                    time.time(),
                ),
            )
        return handoff_id

    def decision(
        self, actor: str, question: str, choice: str, evidence: dict[str, Any] | str
    ) -> str:
        decision_id = f"decision-{uuid.uuid4().hex[:10]}"
        value = (
            evidence
            if isinstance(evidence, str)
            else json.dumps(evidence, sort_keys=True)
        )
        with closing(connect(self.root)) as conn, conn:
            conn.execute(
                "INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?, ?)",
                (decision_id, self.run_id, actor, question, choice, value, time.time()),
            )
        return decision_id

    def message(
        self, sender: str, recipient: str, kind: str, body: dict[str, Any] | str
    ) -> str:
        message_id = f"message-{uuid.uuid4().hex[:10]}"
        value = body if isinstance(body, str) else json.dumps(body, sort_keys=True)
        with closing(connect(self.root)) as conn, conn:
            conn.execute(
                "INSERT INTO agent_messages VALUES (?, ?, ?, ?, ?, ?, ?)",
                (message_id, self.run_id, sender, recipient, kind, value, time.time()),
            )
        return message_id

    def approval(self, action: str, reason: str, status: str = "pending") -> str:
        approval_id = f"approval-{uuid.uuid4().hex[:10]}"
        with closing(connect(self.root)) as conn, conn:
            conn.execute(
                "INSERT INTO approvals VALUES (?, ?, ?, ?, ?, ?)",
                (approval_id, self.run_id, action, reason, status, time.time()),
            )
        return approval_id

    def state(self) -> dict[str, Any]:
        with closing(connect(self.root)) as conn:
            out: dict[str, Any] = {}
            for table in (
                "runs",
                "subtasks",
                "scorecard",
                "run_events",
                "artifacts",
                "handoffs",
                "decisions",
                "agent_messages",
                "approvals",
            ):
                rows = conn.execute(
                    f"SELECT * FROM {table} WHERE run_id = ? ORDER BY rowid DESC LIMIT 200",
                    (self.run_id,),
                ).fetchall()
                out[table] = [dict(row) for row in rows]
            costs = [
                float(row.get("usd", 0.0) or 0.0) for row in out.get("scorecard", [])
            ]
            events = out.get("run_events", [])
            last_event = max(
                (float(row.get("created_at", 0.0)) for row in events), default=0.0
            )
            out["panel"] = {
                "agent_cost_usd": round(sum(costs), 6),
                "stuck": bool(last_event and time.time() - last_event > 60),
            }
            return out
