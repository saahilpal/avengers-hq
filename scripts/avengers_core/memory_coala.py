"""CoALA L0 memory compiled over SQLite with correction scoring and commit/AST stale decay."""

import ast
import hashlib
import os
import sqlite3
import subprocess
from contextlib import closing
from datetime import UTC, datetime

from .contracts import ToolResult, resolve_state_dir


def _db_path(repo_root: str) -> str:
    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    return os.path.join(state_dir, "coala_memory.db")


def _connect(repo_root: str) -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path(repo_root))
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
            supersedes INTEGER
        )
        """
    )
    cols = {r[1] for r in conn.execute("PRAGMA table_info(memories)").fetchall()}
    if "target_file" not in cols:
        conn.execute("ALTER TABLE memories ADD COLUMN target_file TEXT DEFAULT ''")
    if "supersedes" not in cols:
        conn.execute("ALTER TABLE memories ADD COLUMN supersedes INTEGER")
    conn.commit()
    return conn


def _head_commit(repo_root: str) -> str:
    return subprocess.run(
        [
            "git",
            "-c",
            "core.fsmonitor=false",
            "-c",
            "core.hooksPath=/dev/null",
            "-C",
            repo_root,
            "rev-parse",
            "--short",
            "HEAD",
        ],
        check=False,
        text=True,
        capture_output=True,
    ).stdout.strip()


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
    state_dir = resolve_state_dir(repo_root)
    mem_dir = (
        os.path.join(repo_root, ".hq/memory")
        if state_dir.endswith(".hq")
        else os.path.join(repo_root, ".agents/memory")
    )
    os.makedirs(mem_dir, exist_ok=True)
    mem_file = os.path.join(mem_dir, f"{hero}.md")
    with closing(_connect(repo_root)) as conn:
        rows = conn.execute(
            "SELECT layer, content, score, valid_from, promote_to_hook FROM memories WHERE hero=? AND status='active' ORDER BY score DESC, id DESC LIMIT 120",
            (hero,),
        ).fetchall()

    sections = {"Semantic": [], "Episodic": [], "Procedural": []}
    for layer, content, score, valid_from, promote in rows:
        tag = " [PROMOTE_TO_HOOK]" if promote else ""
        sections.setdefault(layer, []).append(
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
    now = datetime.now(UTC).strftime("%Y-%m-%d")
    commit = _head_commit(repo_root)
    ahash = _ast_hash(os.path.join(repo_root, target_file)) if target_file else ""

    if sub == "add":
        with closing(_connect(repo_root)) as conn:
            if supersedes_id is not None:
                conn.execute(
                    "UPDATE memories SET status='superseded' WHERE id=? AND hero=?",
                    (supersedes_id, hero),
                )
            conn.execute(
                "INSERT INTO memories (hero, layer, content, score, corrections, anchor_commit, ast_hash, target_file, valid_from, supersedes) VALUES (?, ?, ?, 0.8, 0, ?, ?, ?, ?, ?)",
                (hero, layer, content, commit, ahash, target_file, now, supersedes_id),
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
                conn.execute(
                    "UPDATE memories SET score=?, corrections=?, promote_to_hook=? WHERE id=?",
                    (new_score, new_corr, promote, mid),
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
        stale_count = 0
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
                    "SELECT id, target_file, ast_hash FROM memories WHERE hero=? AND target_file!='' AND status='active'",
                    (hero,),
                ).fetchall()
                for mid, tf, old_h in rows:
                    if old_h and _ast_hash(os.path.join(repo_root, tf)) != old_h:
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
        q = f"%{content.lower()}%"
        with closing(_connect(repo_root)) as conn:
            rows = conn.execute(
                "SELECT id, layer, content, score, target_file FROM memories WHERE hero=? AND status='active' AND (LOWER(content) LIKE ? OR LOWER(target_file) LIKE ?) ORDER BY score DESC, id DESC LIMIT 20",
                (hero, q, q),
            ).fetchall()
        return ToolResult(
            ok=True, data={"hero": hero, "query": content, "entries": rows}
        )

    return ToolResult(ok=False, error_code="UNKNOWN_SUBCMD", data=sub)
