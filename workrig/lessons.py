"""Atomic .workrig/lessons.jsonl store with 30-day TTL and SQLite FTS5 BM25 cache."""

from __future__ import annotations

import fcntl
import json
import re
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

from .blackboard import connect

TTL_SECONDS = 30 * 24 * 3600


def lessons_path(repo_root: Path) -> Path:
    d = repo_root / ".workrig"
    d.mkdir(parents=True, exist_ok=True)
    return d / "lessons.jsonl"


def load_lessons(
    repo_root: Path, include_expired: bool = False
) -> list[dict[str, Any]]:
    p = lessons_path(repo_root)
    if not p.exists():
        return []
    now = int(time.time())
    out: list[dict[str, Any]] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            rec = json.loads(s)
        except json.JSONDecodeError:
            continue
        if include_expired or int(rec.get("expires_at", 0)) > now:
            out.append(rec)
    return out


def _write_lessons(repo_root: Path, records: list[dict[str, Any]]) -> None:
    p = lessons_path(repo_root)
    lp = p.with_suffix(".lock")
    with lp.open("a+", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        tmp = p.with_suffix(".jsonl.tmp")
        body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
        tmp.write_text(body, encoding="utf-8")
        tmp.replace(p)
    rebuild_fts(repo_root, records)


def rebuild_fts(repo_root: Path, records: list[dict[str, Any]] | None = None) -> None:
    rows = records if records is not None else load_lessons(repo_root)
    with closing(connect(repo_root)) as conn, conn:
        conn.execute("DELETE FROM lessons_fts")
        for r in rows:
            conn.execute(
                "INSERT INTO lessons_fts (id, text, origin) VALUES (?, ?, ?)",
                (r["id"], r["text"], r.get("origin", "manual")),
            )


def add_lesson(
    repo_root: Path,
    text: str,
    origin: str = "manual",
    ttl_seconds: int = TTL_SECONDS,
) -> dict[str, Any]:
    now = int(time.time())
    rec = {
        "id": f"les-{uuid.uuid4().hex[:8]}",
        "helpful": 0,
        "harmful": 0,
        "text": text.strip(),
        "origin": origin,
        "expires_at": now + ttl_seconds,
    }
    p = lessons_path(repo_root)
    lp = p.with_suffix(".lock")
    with lp.open("a+", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        with p.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with closing(connect(repo_root)) as conn, conn:
        conn.execute(
            "INSERT INTO lessons_fts (id, text, origin) VALUES (?, ?, ?)",
            (rec["id"], rec["text"], rec["origin"]),
        )
    return rec


def search_lessons(repo_root: Path, query: str, limit: int = 3) -> list[dict[str, Any]]:
    toks = re.findall(r"[a-zA-Z0-9_]{2,}", query.lower())
    if not toks:
        return load_lessons(repo_root)[:limit]
    fq = " OR ".join(f'"{t}"' for t in toks[:10])
    with closing(connect(repo_root)) as conn:
        cnt = conn.execute("SELECT count(*) FROM lessons_fts").fetchone()[0]
        if cnt == 0 and load_lessons(repo_root):
            conn.close()
            rebuild_fts(repo_root)
            conn = connect(repo_root)
        try:
            rows = conn.execute(
                "SELECT id, text, origin FROM lessons_fts WHERE lessons_fts MATCH ? ORDER BY bm25(lessons_fts) LIMIT ?",
                (fq, limit),
            ).fetchall()
            return [dict(r) for r in rows]
        except sqlite3.OperationalError:
            return []


def prune_lessons(repo_root: Path) -> int:
    all_rows = load_lessons(repo_root, include_expired=True)
    active = load_lessons(repo_root, include_expired=False)
    removed = len(all_rows) - len(active)
    _write_lessons(repo_root, active)
    return removed


def promote_lesson(repo_root: Path, lesson_id: str) -> bool:
    return reinforce_lesson(repo_root, lesson_id, helpful=True)


def reinforce_lesson(repo_root: Path, lesson_id: str, helpful: bool = True) -> bool:
    """Update helpful/harmful reinforcement counters; auto-drop chronically harmful lessons."""
    rows = load_lessons(repo_root, include_expired=True)
    updated = False
    kept: list[dict[str, Any]] = []
    for r in rows:
        if r["id"] == lesson_id:
            updated = True
            if helpful:
                r["helpful"] = int(r.get("helpful", 0)) + 1
                r["expires_at"] = int(time.time()) + TTL_SECONDS
                kept.append(r)
            else:
                r["harmful"] = int(r.get("harmful", 0)) + 1
                if r["harmful"] >= 3 and r["harmful"] > int(r.get("helpful", 0)):
                    continue  # Auto-prune consistently harmful lesson
                kept.append(r)
        else:
            kept.append(r)
    if updated:
        _write_lessons(repo_root, kept)
    return updated
