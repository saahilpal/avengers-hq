"""CoALA L0 memory compiled over SQLite with correction scoring and commit/AST stale decay."""

import ast
import hashlib
import os
import re
import sqlite3
from contextlib import closing
from datetime import UTC, datetime

from .contracts import ToolResult, redact_secrets, resolve_state_dir
from .quarantine import quarantine_untrusted_text, safe_git_cmd, safe_rel_path

VALID_LAYERS = {"Semantic", "Episodic", "Procedural"}
_HALF_LIFE_BY_LAYER = {"Episodic": 30.0, "Procedural": 60.0, "Semantic": 90.0}
_TTL_BY_LAYER = {"Episodic": 90, "Procedural": 180, "Semantic": 365}


def _db_path(repo_root: str) -> str:
    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    return os.path.join(state_dir, "coala_memory.db")


def _connect(repo_root: str) -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path(repo_root), timeout=10.0)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hero TEXT NOT NULL,
            layer TEXT NOT NULL,
            content TEXT NOT NULL,
            score REAL NOT NULL DEFAULT 0.8,
            corrections INTEGER NOT NULL DEFAULT 0,
            anchor_commit TEXT,
            ast_hash TEXT,
            target_file TEXT DEFAULT '',
            valid_from TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            promote_to_hook INTEGER NOT NULL DEFAULT 0,
            supersedes INTEGER,
            valid_to TEXT DEFAULT '',
            superseded_by INTEGER,
            ttl_days INTEGER DEFAULT 90,
            topic_key TEXT DEFAULT ''
        )
        """
    )
    cols = {r[1] for r in conn.execute("PRAGMA table_info(memories)").fetchall()}
    if "target_file" not in cols:
        conn.execute("ALTER TABLE memories ADD COLUMN target_file TEXT DEFAULT ''")
    if "supersedes" not in cols:
        conn.execute("ALTER TABLE memories ADD COLUMN supersedes INTEGER")
    if "valid_to" not in cols:
        conn.execute("ALTER TABLE memories ADD COLUMN valid_to TEXT DEFAULT ''")
    if "superseded_by" not in cols:
        conn.execute("ALTER TABLE memories ADD COLUMN superseded_by INTEGER")
    if "ttl_days" not in cols:
        conn.execute("ALTER TABLE memories ADD COLUMN ttl_days INTEGER DEFAULT 90")
    if "topic_key" not in cols:
        conn.execute("ALTER TABLE memories ADD COLUMN topic_key TEXT DEFAULT ''")
    conn.executescript(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
            content, target_file, topic_key,
            content='memories', content_rowid='id',
            tokenize='porter unicode61'
        );
        CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
            INSERT INTO memories_fts(rowid, content, target_file, topic_key)
            VALUES (new.id, new.content, COALESCE(new.target_file, ''), COALESCE(new.topic_key, ''));
        END;
        CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
            INSERT INTO memories_fts(memories_fts, rowid, content, target_file, topic_key)
            VALUES ('delete', old.id, old.content, COALESCE(old.target_file, ''), COALESCE(old.topic_key, ''));
        END;
        CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
            INSERT INTO memories_fts(memories_fts, rowid, content, target_file, topic_key)
            VALUES ('delete', old.id, old.content, COALESCE(old.target_file, ''), COALESCE(old.topic_key, ''));
            INSERT INTO memories_fts(rowid, content, target_file, topic_key)
            VALUES (new.id, new.content, COALESCE(new.target_file, ''), COALESCE(new.topic_key, ''));
        END;
        """
    )
    conn.commit()
    return conn


def _head_commit(repo_root: str) -> str:
    return safe_git_cmd(repo_root, "rev-parse", "--short", "HEAD").stdout.strip()


def _ast_hash(path: str) -> str:
    if not path or not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8", errors="ignore") as f:
        txt = f.read()
    try:
        dump = ast.dump(ast.parse(txt))
    except SyntaxError:
        dump = txt
    return hashlib.sha256(dump.encode("utf-8")).hexdigest()[:16]


def compile_markdown(repo_root: str, hero: str) -> str:
    if not re.match(r"^[A-Za-z0-9_-]+$", hero):
        raise ValueError(f"Invalid hero: {hero!r}")
    state_dir = resolve_state_dir(repo_root)
    mem_dir = (
        os.path.join(repo_root, ".hq/memory")
        if state_dir.endswith(".hq")
        else os.path.join(repo_root, ".agents/memory")
    )
    os.makedirs(mem_dir, exist_ok=True)
    mem_file = os.path.join(mem_dir, f"{hero}.md")
    sections = {"Semantic": [], "Episodic": [], "Procedural": []}
    with closing(_connect(repo_root)) as conn:
        for lyr, cap in (("Semantic", 40), ("Episodic", 40), ("Procedural", 60)):
            rows = conn.execute(
                "SELECT content, score, valid_from, promote_to_hook FROM memories WHERE hero=? AND layer=? AND status='active' ORDER BY score DESC, id DESC LIMIT ?",
                (hero, lyr, cap),
            ).fetchall()
            for content, score, valid_from, promote in rows:
                tag = " [PROMOTE_TO_HOOK]" if promote else ""
                sections[lyr].append(
                    f"- [{valid_from} | score: {score:.1f}]{tag} {content}"
                )

    out = [
        f"# {hero} — Repo-Scoped 3-Layer Memory (Max 200 Lines)",
        "",
        "## Semantic (Distilled Facts)",
        *sections["Semantic"],
        "",
        "## Episodic / Reflexion (Failure Critiques)",
        *sections["Episodic"],
        "",
        "## Procedural (Proven Playbooks & Instincts)",
        *sections["Procedural"],
    ]
    text = "\n".join(out[:195]) + "\n"
    with open(mem_file, "w", encoding="utf-8") as f:
        f.write(text)
    return mem_file


def memory_op(
    repo_root: str,
    sub: str,
    hero: str,
    content: str = "",
    layer: str = "Procedural",
    target_file: str = "",
    supersedes_id: int | None = None,
) -> ToolResult:
    if not hero or not re.match(r"^[A-Za-z0-9_-]+$", hero):
        return ToolResult(ok=False, error_code="INVALID_HERO", data=hero)
    if layer not in VALID_LAYERS:
        return ToolResult(ok=False, error_code="INVALID_LAYER", data=layer)
    now = datetime.now(UTC).strftime("%Y-%m-%d")
    commit = _head_commit(repo_root)
    ahash = ""
    if target_file:
        try:
            ahash = _ast_hash(safe_rel_path(repo_root, target_file))
        except ValueError as exc:
            return ToolResult(ok=False, error_code="INVALID_TARGET_FILE", data=str(exc))

    if sub == "add":
        if not content.strip():
            return ToolResult(
                ok=False,
                error_code="EMPTY_CONTENT",
                data="Memory content cannot be empty",
            )
        clean_content = redact_secrets(
            quarantine_untrusted_text(content)["sanitized_text"]
        )
        ttl_days = _TTL_BY_LAYER.get(layer, 90)
        new_toks = set(re.findall(r"[a-z0-9]{2,}", clean_content.lower()))
        neg_words = {"never", "avoid", "disable", "not", "forbid", "ban", "false"}
        new_neg = bool(new_toks & neg_words)
        with closing(_connect(repo_root)) as conn:
            auto_super = supersedes_id
            if auto_super is None:
                cands = conn.execute(
                    "SELECT id, content, score FROM memories WHERE hero=? AND layer=? AND status='active' ORDER BY id DESC LIMIT 10",
                    (hero, layer),
                ).fetchall()
                for cid, ctxt, cscore in cands:
                    old_toks = set(re.findall(r"[a-z0-9]{2,}", ctxt.lower()))
                    union = new_toks | old_toks
                    jacc = (len(new_toks & old_toks) / len(union)) if union else 0.0
                    old_neg = bool(old_toks & neg_words)
                    if jacc >= 0.85 and new_neg == old_neg:
                        refreshed = min(1.0, round(max(float(cscore), 0.8) + 0.05, 2))
                        conn.execute(
                            "UPDATE memories SET valid_from=?, anchor_commit=?, score=? WHERE id=?",
                            (now, commit, refreshed, cid),
                        )
                        conn.commit()
                        path = compile_markdown(repo_root, hero)
                        return ToolResult(
                            ok=True,
                            data={
                                "hero": hero,
                                "compiled": path,
                                "anchor_commit": commit,
                                "refreshed_id": cid,
                            },
                        )
                    if jacc >= 0.45 and new_neg != old_neg:
                        auto_super = cid
                        break
            cur = conn.execute(
                "INSERT INTO memories (hero, layer, content, score, corrections, anchor_commit, ast_hash, target_file, valid_from, supersedes, ttl_days) VALUES (?, ?, ?, 0.8, 0, ?, ?, ?, ?, ?, ?)",
                (
                    hero,
                    layer,
                    clean_content,
                    commit,
                    ahash,
                    target_file,
                    now,
                    auto_super,
                    ttl_days,
                ),
            )
            new_id = cur.lastrowid
            if auto_super is not None:
                conn.execute(
                    "UPDATE memories SET status='superseded', valid_to=?, superseded_by=? WHERE id=? AND hero=?",
                    (now, new_id, auto_super, hero),
                )
            conn.commit()
        path = compile_markdown(repo_root, hero)
        return ToolResult(
            ok=True, data={"hero": hero, "compiled": path, "anchor_commit": commit}
        )

    if sub == "correct":
        with closing(_connect(repo_root)) as conn:
            row = conn.execute(
                "SELECT id, score, corrections FROM memories WHERE hero=? AND content=? AND status='active'",
                (hero, content),
            ).fetchone()
            if row:
                mid, score, corr = row
                new_score = max(0.0, round(score - 0.2, 2))
                new_corr = corr + 1
                promote = 1 if new_corr >= 2 else 0
                new_status = "stale" if new_score <= 0.0 else "active"
                conn.execute(
                    "UPDATE memories SET score=?, corrections=?, promote_to_hook=?, status=? WHERE id=?",
                    (new_score, new_corr, promote, new_status, mid),
                )
            else:
                new_score, new_corr, promote = 0.6, 1, 0
                conn.execute(
                    "INSERT INTO memories (hero, layer, content, score, corrections, anchor_commit, ast_hash, target_file, valid_from, promote_to_hook) VALUES (?, 'Procedural', ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        hero,
                        content,
                        new_score,
                        new_corr,
                        commit,
                        ahash,
                        target_file,
                        now,
                        promote,
                    ),
                )
            conn.commit()
        compile_markdown(repo_root, hero)
        return ToolResult(
            ok=True,
            data={
                "hero": hero,
                "score": new_score,
                "corrections": new_corr,
                "promote_to_hook": bool(promote),
            },
        )

    if sub == "prune":
        import math

        stale_count = 0
        now_dt = datetime.now(UTC)
        with closing(_connect(repo_root)) as conn:
            if target_file:
                cur_hash = _ast_hash(os.path.join(repo_root, target_file))
                cur = conn.execute(
                    "UPDATE memories SET status='stale' WHERE hero=? AND target_file=? AND ast_hash!='' AND ast_hash!=? AND status='active'",
                    (hero, target_file, cur_hash),
                )
                stale_count = cur.rowcount
            else:
                rows = conn.execute(
                    "SELECT id, layer, target_file, ast_hash, valid_from, score, promote_to_hook, ttl_days FROM memories WHERE hero=? AND status='active'",
                    (hero,),
                ).fetchall()
                for mid, lyr, tf, old_h, vf, sc, prom, ttl_d in rows:
                    if tf and old_h and _ast_hash(os.path.join(repo_root, tf)) != old_h:
                        conn.execute(
                            "UPDATE memories SET status='stale' WHERE id=?", (mid,)
                        )
                        stale_count += 1
                        continue
                    try:
                        age_days = max(
                            0.0,
                            (
                                now_dt
                                - datetime.strptime(vf, "%Y-%m-%d").replace(tzinfo=UTC)
                            ).total_seconds()
                            / 86400.0,
                        )
                    except ValueError:
                        age_days = 0.0
                    hl = _HALF_LIFE_BY_LAYER.get(lyr, 30.0)
                    eff = float(sc) * math.exp(-math.log(2.0) * age_days / hl)
                    ttl_lim = int(ttl_d or _TTL_BY_LAYER.get(lyr, 90))
                    if not prom and (age_days > ttl_lim or eff < 0.20):
                        conn.execute(
                            "UPDATE memories SET status='stale' WHERE id=?", (mid,)
                        )
                        stale_count += 1
            conn.commit()
        compile_markdown(repo_root, hero)
        return ToolResult(ok=True, data={"hero": hero, "pruned_stale": stale_count})

    if sub == "list":
        with closing(_connect(repo_root)) as conn:
            rows = conn.execute(
                "SELECT id, layer, content, score, corrections, status, promote_to_hook FROM memories WHERE hero=? AND status='active' ORDER BY score DESC, id DESC",
                (hero,),
            ).fetchall()
        return ToolResult(ok=True, data={"hero": hero, "entries": rows})

    if sub == "search":
        toks = re.findall(r"[a-z0-9]{2,}", content.lower())
        fq = " OR ".join(f'"{t}"' for t in toks[:12])
        with closing(_connect(repo_root)) as conn:
            rows = []
            if fq:
                try:
                    rows = conn.execute(
                        "SELECT m.id, m.layer, m.content, m.score, m.target_file FROM memories_fts f JOIN memories m ON m.id = f.rowid WHERE memories_fts MATCH ? AND m.hero=? AND m.status='active' ORDER BY (0.65 * (ABS(bm25(memories_fts)) / (1.0 + ABS(bm25(memories_fts)))) + 0.35 * m.score) DESC, m.id DESC LIMIT 20",
                        (fq, hero),
                    ).fetchall()
                except sqlite3.OperationalError:
                    rows = []
            if not rows:
                q = f"%{content.lower()}%"
                rows = conn.execute(
                    "SELECT id, layer, content, score, target_file FROM memories WHERE hero=? AND status='active' AND (LOWER(content) LIKE ? OR LOWER(target_file) LIKE ?) ORDER BY score DESC, id DESC LIMIT 20",
                    (hero, q, q),
                ).fetchall()
        return ToolResult(
            ok=True, data={"hero": hero, "query": content, "entries": rows}
        )

    return ToolResult(ok=False, error_code="UNKNOWN_SUBCMD", data=sub)
