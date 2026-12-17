"""4-Layer Laya Classifier & UCB1 Bandit Router (`router.db` with SQLite FTS5 + trigram)."""

import hashlib
import math
import os
import re
import sqlite3
import time
from contextlib import closing
from typing import Any

from .contracts import resolve_state_dir

_HALF_LIFE_DAYS = 14.0


def _router_db_path(repo_root: str) -> str:
    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    return os.path.join(state_dir, "router.db")


def _connect_router(repo_root: str) -> sqlite3.Connection:
    conn = sqlite3.connect(_router_db_path(repo_root), timeout=10.0)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS skills_meta (
            skill_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            triggers TEXT NOT NULL DEFAULT '',
            negative_triggers TEXT NOT NULL DEFAULT '',
            body_summary TEXT NOT NULL DEFAULT '',
            tree_hash TEXT NOT NULL,
            allowed_heroes TEXT NOT NULL DEFAULT '*'
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS skills_fts USING fts5(
            skill_id UNINDEXED, name, description, triggers, body_summary,
            tokenize='porter unicode61 remove_diacritics 2'
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS skills_trigram USING fts5(
            skill_id UNINDEXED, text,
            tokenize='trigram case_sensitive 0'
        );
        CREATE TABLE IF NOT EXISTS router_bandit_stats (
            context_bucket TEXT NOT NULL,
            skill_id TEXT NOT NULL,
            pulls REAL NOT NULL DEFAULT 0.0,
            reward_sum REAL NOT NULL DEFAULT 0.0,
            last_updated_ts REAL NOT NULL,
            PRIMARY KEY (context_bucket, skill_id)
        );
        """
    )
    conn.commit()
    return conn


def _parse_skill_doc(skill_path: str) -> dict[str, str]:
    with open(skill_path, encoding="utf-8", errors="ignore") as f:
        raw = f.read()
    name = os.path.basename(os.path.dirname(skill_path))
    desc = ""
    triggers = ""
    neg = ""
    body = raw
    if raw.startswith("---\n"):
        parts = raw.split("\n---\n", 1)
        if len(parts) == 2:
            fm, body = parts[0][4:], parts[1]
            for ln in fm.splitlines():
                if ln.startswith("name:"):
                    name = ln.split(":", 1)[1].strip().strip("\"'")
                elif ln.startswith("description:"):
                    desc = ln.split(":", 1)[1].strip().strip("\"'")
                elif ln.startswith("triggers:"):
                    triggers = ln.split(":", 1)[1].strip().strip("\"'[]")
    m_when = re.search(
        r"##\s*When to Use\s*\n([\s\S]*?)(?:\n##|\Z)", body, re.IGNORECASE
    )
    m_not = re.search(
        r"##\s*When Not to Use\s*\n([\s\S]*?)(?:\n##|\Z)", body, re.IGNORECASE
    )
    when_txt = m_when.group(1).strip() if m_when else ""
    if m_not:
        neg = m_not.group(1).strip()[:300]
    summary = re.sub(r"\s+", " ", f"{when_txt} {body[:600]}").strip()[:800]
    return {
        "name": name,
        "description": desc,
        "triggers": triggers or when_txt[:200],
        "negative_triggers": neg,
        "body_summary": summary,
    }


def _file_tree_hash(sdir: str) -> str:
    h = hashlib.sha256()
    for root, _, files in sorted(os.walk(sdir, followlinks=False)):
        for fn in sorted(files):
            fp = os.path.join(root, fn)
            if os.path.islink(fp):
                continue
            h.update(os.path.relpath(fp, sdir).encode("utf-8"))
            try:
                with open(fp, "rb") as f:
                    h.update(f.read())
            except OSError:
                continue
    return h.hexdigest()[:16]


def sync_skills_index(
    repo_root: str, catalog: dict[str, str], enabled: set[str] | None = None
) -> None:
    """Incrementally sync enabled skills into router.db keyed by tree_hash."""
    active_ids = {s for s in catalog if enabled is None or s in enabled}
    with closing(_connect_router(repo_root)) as conn:
        existing = {
            r[0]: r[1]
            for r in conn.execute(
                "SELECT skill_id, tree_hash FROM skills_meta"
            ).fetchall()
        }
        removed = set(existing) - active_ids
        for sid in removed:
            conn.execute("DELETE FROM skills_meta WHERE skill_id=?", (sid,))
            conn.execute("DELETE FROM skills_fts WHERE skill_id=?", (sid,))
            conn.execute("DELETE FROM skills_trigram WHERE skill_id=?", (sid,))

        for sid in sorted(active_ids):
            sdir = catalog[sid]
            sp = os.path.join(sdir, "SKILL.md")
            if not os.path.isfile(sp):
                continue
            th = _file_tree_hash(sdir)
            if existing.get(sid) == th:
                continue
            parsed = _parse_skill_doc(sp)
            conn.execute("DELETE FROM skills_meta WHERE skill_id=?", (sid,))
            conn.execute("DELETE FROM skills_fts WHERE skill_id=?", (sid,))
            conn.execute("DELETE FROM skills_trigram WHERE skill_id=?", (sid,))
            conn.execute(
                "INSERT INTO skills_meta (skill_id, name, description, triggers, negative_triggers, body_summary, tree_hash) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    sid,
                    parsed["name"],
                    parsed["description"],
                    parsed["triggers"],
                    parsed["negative_triggers"],
                    parsed["body_summary"],
                    th,
                ),
            )
            conn.execute(
                "INSERT INTO skills_fts (skill_id, name, description, triggers, body_summary) VALUES (?, ?, ?, ?, ?)",
                (
                    sid,
                    parsed["name"],
                    parsed["description"],
                    parsed["triggers"],
                    parsed["body_summary"],
                ),
            )
            tri_txt = f"{parsed['name']} {parsed['description']} {parsed['triggers']}"
            conn.execute(
                "INSERT INTO skills_trigram (skill_id, text) VALUES (?, ?)",
                (sid, tri_txt),
            )
        conn.commit()


def _fts_query(text: str) -> str:
    toks = [
        t
        for t in re.findall(r"[a-z0-9]{2,}", text.lower())
        if t not in {"and", "the", "for", "with", "that", "this"}
    ]
    if not toks:
        return ""
    return " OR ".join(f'"{t}"*' if len(t) < 3 else f'"{t}"' for t in toks[:16])


def _norm_bm25(raw: float) -> float:
    mag = abs(raw)
    return mag / (1.0 + mag)


def _ucb1_bonus(
    conn: sqlite3.Connection,
    bucket: str,
    skill_id: str,
    total_pulls: float,
    now_ts: float,
) -> float:
    row = conn.execute(
        "SELECT pulls, reward_sum, last_updated_ts FROM router_bandit_stats WHERE context_bucket=? AND skill_id=?",
        (bucket, skill_id),
    ).fetchone()
    if row:
        n_raw, s_raw, last_ts = row
        dt_days = max(0.0, (now_ts - last_ts) / 86400.0)
        gamma = math.exp(-math.log(2.0) * dt_days / _HALF_LIFE_DAYS)
        n_arm, s_arm = n_raw * gamma, s_raw * gamma
    else:
        n_arm, s_arm = 0.0, 0.0
    alpha0, n0, c = 1.0, 2.0, 0.35
    mu = (s_arm + alpha0) / (n_arm + n0)
    explore = c * math.sqrt(math.log(max(math.e, total_pulls + n0)) / (n_arm + n0))
    return min(1.0, mu + explore)


def record_router_outcome(
    repo_root: str, skill_ids: list[str], hero: str, domain: str, reward: float
) -> None:
    """Update decaying bandit stats after review_gate/eval outcome (reward in [0, 1])."""
    now_ts = time.time()
    r_val = max(0.0, min(1.0, float(reward)))
    bucket = f"{hero.lower()}:{domain.lower()}"
    with closing(_connect_router(repo_root)) as conn:
        for sid in skill_ids:
            for b in (bucket, f"global:{domain.lower()}", "global:*"):
                row = conn.execute(
                    "SELECT pulls, reward_sum, last_updated_ts FROM router_bandit_stats WHERE context_bucket=? AND skill_id=?",
                    (b, sid),
                ).fetchone()
                if row:
                    dt_days = max(0.0, (now_ts - row[2]) / 86400.0)
                    gamma = math.exp(-math.log(2.0) * dt_days / _HALF_LIFE_DAYS)
                    n_new = row[0] * gamma + 1.0
                    s_new = row[1] * gamma + r_val
                    conn.execute(
                        "UPDATE router_bandit_stats SET pulls=?, reward_sum=?, last_updated_ts=? WHERE context_bucket=? AND skill_id=?",
                        (n_new, s_new, now_ts, b, sid),
                    )
                else:
                    conn.execute(
                        "INSERT INTO router_bandit_stats (context_bucket, skill_id, pulls, reward_sum, last_updated_ts) VALUES (?, ?, 1.0, ?, ?)",
                        (b, sid, r_val, now_ts),
                    )
        conn.commit()


def route_skills(
    repo_root: str,
    catalog: dict[str, str],
    query: str,
    hero: str = "cap",
    top_k: int = 3,
    enabled: set[str] | None = None,
) -> list[dict[str, Any]]:
    """4-Layer Laya skill selector: Gate -> FTS5 BM25 -> Trigram -> Intent+UCB1."""
    sync_skills_index(repo_root, catalog, enabled=enabled)
    fq = _fts_query(query)
    if not fq:
        return []
    q_low = query.lower()
    now_ts = time.time()
    bucket = f"{hero.lower()}:general"

    with closing(_connect_router(repo_root)) as conn:
        bm25_scores: dict[str, float] = {}
        try:
            for sid, raw_b in conn.execute(
                "SELECT skill_id, bm25(skills_fts, 0.0, 5.0, 2.5, 3.0, 1.0) AS b FROM skills_fts WHERE skills_fts MATCH ? ORDER BY b LIMIT 25",
                (fq,),
            ).fetchall():
                bm25_scores[sid] = _norm_bm25(float(raw_b))
        except sqlite3.OperationalError:
            pass

        tri_scores: dict[str, float] = {}
        top_bm25 = max(bm25_scores.values(), default=0.0)
        q_clean = re.sub(r"[^a-z0-9 ]+", " ", q_low).strip()
        if len(q_clean) >= 3 and (len(bm25_scores) < top_k or top_bm25 < 0.35):
            tri_toks = [t for t in q_clean.split() if len(t) >= 3][:8]
            if tri_toks:
                tq = " OR ".join(f'"{t}"' for t in tri_toks)
                try:
                    for sid, raw_t in conn.execute(
                        "SELECT skill_id, bm25(skills_trigram) AS b FROM skills_trigram WHERE skills_trigram MATCH ? ORDER BY b LIMIT 25",
                        (tq,),
                    ).fetchall():
                        tri_scores[sid] = _norm_bm25(float(raw_t))
                except sqlite3.OperationalError:
                    pass

        candidates = set(bm25_scores) | set(tri_scores)
        total_pulls = float(
            conn.execute(
                "SELECT COALESCE(SUM(pulls), 0.0) FROM router_bandit_stats WHERE context_bucket=?",
                (bucket,),
            ).fetchone()[0]
        )

        ranked: list[dict[str, Any]] = []
        for sid in candidates:
            b_sc = bm25_scores.get(sid, 0.0)
            t_sc = tri_scores.get(sid, 0.0)
            if max(b_sc, t_sc) < 0.05:
                continue
            meta = conn.execute(
                "SELECT name, description, negative_triggers FROM skills_meta WHERE skill_id=?",
                (sid,),
            ).fetchone()
            if not meta:
                continue
            _name, desc, neg = meta
            intent = 0.0
            for tok in re.findall(r"[a-z0-9]{3,}", sid.lower()):
                if tok in q_low:
                    intent += 0.08
            intent = min(0.25, intent)
            neg_penalty = 0.0
            if neg:
                neg_hits = sum(
                    1
                    for tok in re.findall(r"[a-z0-9]{4,}", neg.lower())
                    if tok in q_low
                )
                if neg_hits >= 3:
                    neg_penalty = 0.15
            ucb = _ucb1_bonus(conn, bucket, sid, total_pulls, now_ts)
            final = max(
                0.0,
                round(0.50 * b_sc + 0.20 * t_sc + intent + 0.30 * ucb - neg_penalty, 4),
            )
            ranked.append(
                {
                    "skill": sid,
                    "score": final,
                    "bm25": round(b_sc, 3),
                    "trigram": round(t_sc, 3),
                    "ucb": round(ucb, 3),
                    "description": desc,
                }
            )
    ranked.sort(key=lambda r: (-r["score"], r["skill"]))
    return ranked[:top_k]


def classify_mission(prompt: str, tier: str = "auto") -> dict[str, Any]:
    """Layer-0 deterministic/policy mission sizing, domain classification, and reviewer routing."""
    low = prompt.lower()
    is_security = any(
        k in low
        for k in (
            "auth",
            "oauth",
            "jwt",
            "secret",
            "security",
            "rbac",
            "injection",
            "ssrf",
            "hmac",
        )
    )
    is_ui = any(
        re.search(rf"\b{k}\b", low)
        for k in (
            "ui",
            "frontend",
            "react",
            "nextjs",
            "form",
            "a11y",
            "wcag",
            "css",
            "tailwind",
        )
    )
    is_eval = any(k in low for k in ("eval", "benchmark", "mutation", "ragas"))

    if tier in {"tiny", "medium", "large"}:
        size = tier
    elif is_security or any(
        k in low
        for k in (
            "architecture",
            "parallel",
            "multi-file",
            "redesign",
            "migration",
            "full stack",
            "rate limiter",
        )
    ):
        size = "large"
    elif (
        any(
            k in low
            for k in (
                "research",
                "compare",
                "endpoint",
                "api",
                "database",
                "sqlite",
                "rag",
                "refactor",
                "design",
            )
        )
        or len(prompt.split()) > 22
    ):
        size = "medium"
    else:
        size = "tiny"

    reviewer = "panther" if is_security else ("hawkeye" if is_eval else "daredevil")
    return {
        "size": size,
        "is_ui": is_ui,
        "is_security": is_security,
        "reviewer_hero": reviewer,
    }
