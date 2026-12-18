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
  run_id TEXT NOT NULL REFERENCES runs(run_id),
  subtask_id TEXT NOT NULL,
  tier TEXT NOT NULL,
  cli TEXT NOT NULL,
  status TEXT NOT NULL,
  worktree_path TEXT NOT NULL,
  pgid INTEGER,
  artifact_path TEXT DEFAULT '',
  verify_stdout TEXT DEFAULT '',
  rejected_approaches TEXT DEFAULT '[]',
  denials INTEGER DEFAULT 0,
  identical_calls INTEGER DEFAULT 0,
  PRIMARY KEY (run_id, subtask_id)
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

CREATE TABLE IF NOT EXISTS run_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL,
  subtask_id TEXT DEFAULT '',
  phase TEXT NOT NULL,
  status TEXT NOT NULL,
  payload TEXT NOT NULL DEFAULT '{}',
  created_at REAL NOT NULL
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


_RUN_COLUMNS = {
    "goal",
    "mode",
    "sandbox",
    "status",
    "pre_ref",
    "pgid",
    "spend_usd",
    "next_decision",
}


def update_run(repo_root: Path, run_id: str, **fields: Any) -> None:
    if not fields:
        return
    unknown = set(fields) - _RUN_COLUMNS
    if unknown:
        raise ValueError(f"Invalid run columns: {sorted(unknown)}")
    fields["updated_at"] = int(time.time())
    cols = ", ".join(f"{k} = ?" for k in fields)
    vals = [*fields.values(), run_id]
    with closing(connect(repo_root)) as conn, conn:
        conn.execute(f"UPDATE runs SET {cols} WHERE run_id = ?", vals)


def add_run_spend(repo_root: Path, run_id: str, delta_usd: float) -> None:
    """Atomically increment spend_usd to prevent concurrent parallel write races."""
    with closing(connect(repo_root)) as conn, conn:
        conn.execute(
            "UPDATE runs SET spend_usd = COALESCE(spend_usd, 0.0) + ?, updated_at = ? WHERE run_id = ?",
            (delta_usd, int(time.time()), run_id),
        )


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
    pgid = extra.get("pgid")
    with closing(connect(repo_root)) as conn, conn:
        conn.execute(
            """INSERT INTO subtasks (run_id, subtask_id, tier, cli, status, worktree_path, pgid,
                                     artifact_path, verify_stdout, rejected_approaches, denials, identical_calls)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(run_id, subtask_id) DO UPDATE SET
                 tier=excluded.tier, cli=excluded.cli, status=excluded.status,
                 worktree_path=excluded.worktree_path,
                 pgid=COALESCE(excluded.pgid, subtasks.pgid),
                 artifact_path=excluded.artifact_path, verify_stdout=excluded.verify_stdout,
                 rejected_approaches=excluded.rejected_approaches,
                 denials=excluded.denials, identical_calls=excluded.identical_calls""",
            (
                run_id,
                subtask_id,
                tier,
                cli,
                status,
                worktree_path,
                pgid,
                extra.get("artifact_path", ""),
                extra.get("verify_stdout", ""),
                rejected,
                int(extra.get("denials", 0)),
                int(extra.get("identical_calls", 0)),
            ),
        )


def update_subtask_pgid(
    repo_root: Path, run_id: str, subtask_id: str, pgid: int
) -> None:
    with closing(connect(repo_root)) as conn, conn:
        conn.execute(
            "UPDATE subtasks SET pgid = ? WHERE run_id = ? AND subtask_id = ?",
            (pgid, run_id, subtask_id),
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


def append_event(
    repo_root: Path,
    run_id: str,
    phase: str,
    status: str,
    payload: dict[str, Any] | None = None,
    subtask_id: str = "",
) -> None:
    """Persist a redacted, append-only lifecycle event for observability and resume."""
    with closing(connect(repo_root)) as conn, conn:
        conn.execute(
            """INSERT INTO run_events
               (run_id, subtask_id, phase, status, payload, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                run_id,
                subtask_id,
                phase,
                status,
                json.dumps(payload or {}, sort_keys=True),
                time.time(),
            ),
        )


def _connect_ro(repo_root: Path) -> sqlite3.Connection | None:
    p = repo_root / ".workrig" / "blackboard.db"
    if not p.is_file():
        return None
    try:
        conn = sqlite3.connect(f"file:{p}?mode=ro", uri=True, timeout=5.0)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.OperationalError:
        return None


def count_runs(repo_root: Path) -> int:
    conn = _connect_ro(repo_root)
    if not conn:
        return 0
    try:
        with closing(conn):
            return int(conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0])
    except sqlite3.OperationalError:
        return 0


def list_events(repo_root: Path, run_id: str, limit: int = 100) -> list[dict[str, Any]]:
    """Return recent lifecycle events without exposing prompts or tool output."""
    conn = _connect_ro(repo_root)
    if not conn:
        return []
    try:
        with closing(conn):
            rows = conn.execute(
                """SELECT id, run_id, subtask_id, phase, status, payload, created_at
                   FROM run_events WHERE run_id = ? ORDER BY id DESC LIMIT ?""",
                (run_id, max(1, min(limit, 1000))),
            ).fetchall()
        return [{**dict(row), "payload": json.loads(row["payload"])} for row in rows]
    except sqlite3.OperationalError:
        return []


def get_run_briefing(
    repo_root: Path, run_id: str | None = None
) -> dict[str, Any] | None:
    conn = _connect_ro(repo_root)
    if not conn:
        return None
    try:
        with closing(conn):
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
    except sqlite3.OperationalError:
        return None
