"""Lean 11-department + skill index router (SQLite FTS5 BM25, <=3 skills per task)."""

import os
import re
import sqlite3
from contextlib import closing

from .contracts import DEPARTMENTS, resolve_state_dir


def _skills_root(team_root: str) -> str:
    return os.path.join(team_root, "skills")


def discover_skills(team_root: str) -> dict[str, dict[str, str]]:
    root = _skills_root(team_root)
    catalog: dict[str, dict[str, str]] = {}
    if not os.path.isdir(root):
        return catalog
    for sname in sorted(os.listdir(root)):
        sp = os.path.join(root, sname, "SKILL.md")
        if not os.path.isfile(sp):
            continue
        with open(sp, encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        desc = ""
        if txt.startswith("---\n"):
            parts = txt.split("\n---\n", 1)
            if len(parts) == 2:
                for ln in parts[0][4:].splitlines():
                    if ln.startswith("description:"):
                        desc = ln.split(":", 1)[1].strip().strip("\"'")
        catalog[sname] = {"path": sp, "desc": desc[:140]}
    return catalog


def get_startup_index(team_root: str) -> dict[str, str]:
    """Startup view: ONLY skill names and 1-line descriptions."""
    return {k: v["desc"] for k, v in discover_skills(team_root).items()}


def load_skill_bodies(
    team_root: str, skill_names: list[str], max_chars_each: int = 1200
) -> str:
    """Load ONLY the selected <=3 SKILL.md files on demand for worker execution."""
    cat = discover_skills(team_root)
    parts: list[str] = []
    for sname in skill_names[:3]:
        info = cat.get(sname)
        if not info:
            continue
        with open(info["path"], encoding="utf-8", errors="ignore") as f:
            parts.append(f"## Skill: {sname}\n{f.read()[:max_chars_each]}")
    return "\n\n".join(parts)


def select_skills(
    repo_root: str, team_root: str, query: str, top_k: int = 3
) -> list[str]:
    cat = discover_skills(team_root)
    if not cat:
        return []
    sdir = resolve_state_dir(repo_root)
    os.makedirs(sdir, exist_ok=True)
    dbp = os.path.join(sdir, "router.db")
    with closing(sqlite3.connect(dbp, timeout=10.0)) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("DROP TABLE IF EXISTS skills_fts")
        conn.execute(
            "CREATE VIRTUAL TABLE skills_fts USING fts5(name, desc, tokenize='porter unicode61')"
        )
        for name, info in cat.items():
            conn.execute(
                "INSERT INTO skills_fts (name, desc) VALUES (?, ?)",
                (name, info["desc"]),
            )
        toks = re.findall(r"[a-z0-9]{2,}", query.lower())
        if not toks:
            return list(cat.keys())[:top_k]
        fq = " OR ".join(f'"{t}"' for t in toks[:12])
        try:
            rows = conn.execute(
                "SELECT name FROM skills_fts WHERE skills_fts MATCH ? ORDER BY bm25(skills_fts, 3.0, 1.5) LIMIT ?",
                (fq, min(3, top_k)),
            ).fetchall()
            picks = [r[0] for r in rows]
        except sqlite3.OperationalError:
            picks = []
    return (
        picks
        or [k for k in ("orchestration", "tdd-worktree", "python-backend") if k in cat][
            : min(3, top_k)
        ]
    )


def route_job(prompt: str) -> dict:
    low = prompt.lower()
    is_ui = any(
        re.search(rf"\b{k}\b", low)
        for k in ("ui", "screen", "css", "react", "form", "a11y")
    )
    is_sec = any(
        k in low
        for k in ("auth", "secret", "security", "rbac", "injection", "package", "pip")
    )
    is_res = any(
        k in low for k in ("research", "compare", "docs", "unverified", "tradeoff")
    )
    is_par = any(
        k in low for k in ("parallel", "independent", "two files", "multi-file")
    )

    if is_par:
        size = "parallel"
    elif (
        is_sec
        or is_res
        or is_ui
        or any(
            k in low
            for k in ("api", "schema", "migration", "bug", "test", "add", "fix")
        )
    ):
        size = "reviewed"
    else:
        size = "solo"

    depts = ["lead"]
    if is_res:
        depts.append("research")
    if is_sec:
        depts.append("security")
    if is_ui:
        depts.append("design")
    if any(k in low for k in ("api", "schema", "architecture")):
        depts.append("architecture")
    depts.extend(["engineering", "quality"])
    return {
        "size": size,
        "departments": [d for d in dict.fromkeys(depts) if d in DEPARTMENTS],
        "needs_research": is_res,
        "is_security": is_sec,
        "is_ui": is_ui,
    }
