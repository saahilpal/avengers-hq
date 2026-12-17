"""SQLite WAL blackboard for runs, subtasks, scorecard, and FTS5 cache."""

from __future__ import annotations

import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from typing import Any

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA busy_timeout=5000;

CREATE TABLE IF NOT EXISTS runs (
  run_id TEXT PRIMARY KEY,
  goal TEXT NOT NULL,
  mode TEXT NOT NULL,
  sandbox TEXT NOT NULL,
  status TEXT NOT NULL,
  pre_ref TEXT NOT NULL,
  pgid INTEGER,
  spend_usd REAL DEFAULT 0.0,
  next_decision TEXT DEFAULT '',
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS subtasks (
  subtask_id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL REFERENCES runs(run_id),
  tier TEXT NOT NULL,
  cli TEXT NOT NULL,
  status TEXT NOT NULL,
  worktree_path TEXT NOT NULL,
  artifact_path TEXT DEFAULT '',
  verify_stdout TEXT DEFAULT '',
  rejected_approaches TEXT DEFAULT '[]',
  denials INTEGER DEFAULT 0,
  identical_calls INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS scorecard (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL,
  task_type TEXT NOT NULL,
  model TEXT NOT NULL,
  passed INTEGER NOT NULL,
  tokens INTEGER DEFAULT 0,
  usd REAL DEFAULT 0.0,
  elapsed_s REAL DEFAULT 0.0,
  created_at INTEGER NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS lessons_fts USING fts5(
  id UNINDEXED,
  text,
  origin UNINDEXED,
  tokenize='porter unicode61'
);
"""


def db_path(repo_root: Path) -> Path:
    d = repo_root / ".workrig"
    d.mkdir(parents=True, exist_ok=True)
    return d / "blackboard.db"


def connect(repo_root: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path(repo_root), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    return conn


def create_run(
    repo_root: Path,
    run_id: str,
    goal: str,
    mode: str,
    sandbox: str,
    pre_ref: str,
) -> None:
    now = int(time.time())
    with closing(connect(repo_root)) as conn, conn:
        conn.execute(
            """INSERT INTO runs (run_id, goal, mode, sandbox, status, pre_ref, created_at, updated_at)
               VALUES (?, ?, ?, ?, 'RUNNING', ?, ?, ?)""",
            (run_id, goal, mode, sandbox, pre_ref, now, now),
        )


def update_run(repo_root: Path, run_id: str, **fields: Any) -> None:
    if not fields:
        return
    fields["updated_at"] = int(time.time())
    cols = ", ".join(f"{k} = ?" for k in fields)
    vals = [*fields.values(), run_id]
    with closing(connect(repo_root)) as conn, conn:
        conn.execute(f"UPDATE runs SET {cols} WHERE run_id = ?", vals)


def upsert_subtask(
    repo_root: Path,
    subtask_id: str,
    run_id: str,
    tier: str,
    cli: str,
    status: str,
    worktree_path: str,
    **extra: Any,
) -> None:
    rejected = json.dumps(extra.get("rejected_approaches", []))
    with closing(connect(repo_root)) as conn, conn:
        conn.execute(
            """INSERT INTO subtasks (subtask_id, run_id, tier, cli, status, worktree_path,
                                     artifact_path, verify_stdout, rejected_approaches, denials, identical_calls)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(subtask_id) DO UPDATE SET
                 tier=excluded.tier, cli=excluded.cli, status=excluded.status,
                 artifact_path=excluded.artifact_path, verify_stdout=excluded.verify_stdout,
                 rejected_approaches=excluded.rejected_approaches,
                 denials=excluded.denials, identical_calls=excluded.identical_calls""",
            (
                subtask_id,
                run_id,
                tier,
                cli,
                status,
                worktree_path,
                extra.get("artifact_path", ""),
                extra.get("verify_stdout", ""),
                rejected,
                int(extra.get("denials", 0)),
                int(extra.get("identical_calls", 0)),
            ),
        )


def record_scorecard(
    repo_root: Path,
    run_id: str,
    task_type: str,
    model: str,
    passed: bool,
    tokens: int = 0,
    usd: float = 0.0,
    elapsed_s: float = 0.0,
) -> None:
    with closing(connect(repo_root)) as conn, conn:
        conn.execute(
            """INSERT INTO scorecard (run_id, task_type, model, passed, tokens, usd, elapsed_s, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                run_id,
                task_type,
                model,
                int(passed),
                tokens,
                usd,
                elapsed_s,
                int(time.time()),
            ),
        )


def get_run_briefing(
    repo_root: Path, run_id: str | None = None
) -> dict[str, Any] | None:
    with closing(connect(repo_root)) as conn:
        if run_id:
            row = conn.execute(
                "SELECT * FROM runs WHERE run_id = ?", (run_id,)
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM runs ORDER BY updated_at DESC LIMIT 1"
            ).fetchone()
        if not row:
            return None
        subs = conn.execute(
            "SELECT * FROM subtasks WHERE run_id = ? ORDER BY subtask_id",
            (row["run_id"],),
        ).fetchall()
        return {"run": dict(row), "subtasks": [dict(s) for s in subs]}
