"""Crash-resumable on-disk state (events.jsonl), atomic writes, failure fingerprints, and FTS5 lessons."""

import fcntl
import json
import os
import re
import sqlite3
import tempfile
import time
import uuid
from contextlib import closing
from typing import Any

from .contracts import resolve_state_dir

STAGES = (
    "INTAKE",
    "SIZED",
    "PLAN",
    "RESEARCH",
    "BUILD",
    "VERIFY_REVIEW",
    "REPORT",
    "LEARN",
    "DONE",
)


def atomic_write(path: str, content: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=parent, prefix=f".{os.path.basename(path)}.tmp.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        dfd = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _mission_dir(repo_root: str, job_id: str) -> str:
    if not re.match(r"^[A-Za-z0-9._-]+$", job_id):
        raise ValueError(f"Invalid job_id: {job_id!r}")
    d = os.path.join(resolve_state_dir(repo_root), "jobs", job_id)
    os.makedirs(d, exist_ok=True)
    return d


def append_event(
    repo_root: str,
    job_id: str,
    stage: str,
    event: str,
    payload: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    jdir = _mission_dir(repo_root, job_id)
    ep = os.path.join(jdir, "events.jsonl")
    lp = os.path.join(jdir, ".events.lock")
    with open(lp, "a+", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        existing = _read_events_locked(ep)
        if idempotency_key:
            for r in existing:
                if r.get("idempotency_key") == idempotency_key:
                    return r
        rec = {
            "seq": (existing[-1]["seq"] + 1) if existing else 1,
            "ts_ns": time.time_ns(),
            "event_id": uuid.uuid4().hex,
            "idempotency_key": idempotency_key,
            "job_id": job_id,
            "stage": stage,
            "event": event,
            "payload": payload or {},
        }
        with open(ep, "a", encoding="utf-8") as ef:
            ef.write(json.dumps(rec, ensure_ascii=False) + "\n")
            ef.flush()
            os.fsync(ef.fileno())
    return rec


def _read_events_locked(ep: str) -> list[dict[str, Any]]:
    if not os.path.exists(ep):
        return []
    with open(ep, "rb") as f:
        lines = f.read().splitlines(keepends=True)
    out: list[dict[str, Any]] = []
    valid_bytes = 0
    for idx, bl in enumerate(lines):
        s = bl.decode("utf-8", errors="replace").strip()
        if not s:
            valid_bytes += len(bl)
            continue
        try:
            out.append(json.loads(s))
            valid_bytes += len(bl)
        except json.JSONDecodeError as exc:
            if idx == len(lines) - 1:
                with open(ep, "r+b") as tf:
                    tf.truncate(valid_bytes)
                    tf.flush()
                    os.fsync(tf.fileno())
                break
            raise RuntimeError(f"Corrupt non-final event line {idx + 1}") from exc
    return out


def load_events(repo_root: str, job_id: str) -> list[dict[str, Any]]:
    jdir = _mission_dir(repo_root, job_id)
    with open(os.path.join(jdir, ".events.lock"), "a+", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        return _read_events_locked(os.path.join(jdir, "events.jsonl"))


def _lessons_db(repo_root: str) -> sqlite3.Connection:
    sdir = resolve_state_dir(repo_root)
    os.makedirs(sdir, exist_ok=True)
    conn = sqlite3.connect(os.path.join(sdir, "lessons.db"), timeout=10.0)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dept TEXT NOT NULL,
            fingerprint TEXT NOT NULL,
            lesson TEXT NOT NULL,
            ts REAL NOT NULL
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS lessons_fts USING fts5(
            lesson, dept, content='lessons', content_rowid='id', tokenize='porter unicode61'
        );
        CREATE TRIGGER IF NOT EXISTS lessons_ai AFTER INSERT ON lessons BEGIN
            INSERT INTO lessons_fts(rowid, lesson, dept) VALUES (new.id, new.lesson, new.dept);
        END;
        """
    )
    conn.commit()
    return conn


def record_lesson(repo_root: str, dept: str, fingerprint: str, lesson: str) -> None:
    with closing(_lessons_db(repo_root)) as conn:
        conn.execute(
            "INSERT INTO lessons (dept, fingerprint, lesson, ts) VALUES (?, ?, ?, ?)",
            (dept, fingerprint, lesson[:500], time.time()),
        )
        conn.commit()


def search_lessons(repo_root: str, query: str, limit: int = 3) -> list[str]:
    toks = re.findall(r"[a-z0-9]{2,}", query.lower())
    if not toks:
        return []
    fq = " OR ".join(f'"{t}"' for t in toks[:10])
    with closing(_lessons_db(repo_root)) as conn:
        try:
            rows = conn.execute(
                "SELECT l.lesson FROM lessons_fts f JOIN lessons l ON l.id = f.rowid WHERE lessons_fts MATCH ? ORDER BY bm25(lessons_fts) LIMIT ?",
                (fq, limit),
            ).fetchall()
            return [r[0] for r in rows]
        except sqlite3.OperationalError:
            return []
