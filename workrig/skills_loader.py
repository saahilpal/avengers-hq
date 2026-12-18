"""Skill playbook auditing, FTS5 BM25 selection, and rg target-file discovery."""

from __future__ import annotations

import re
import shutil
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path


def audit_skills(max_lines: int = 30) -> list[str]:
    """Validate all skills/*/SKILL.md files stay concise (<=max_lines) with valid frontmatter."""
    sroot = Path(__file__).resolve().parent.parent / "skills"
    issues: list[str] = []
    if not sroot.is_dir():
        return issues
    for sp in sorted(sroot.glob("*/SKILL.md")):
        lines = sp.read_text(encoding="utf-8", errors="ignore").splitlines()
        if len(lines) > max_lines:
            issues.append(f"{sp.parent.name}: {len(lines)} lines > {max_lines}")
        head = "\n".join(lines[:8])
        if "name:" not in head or "description:" not in head:
            issues.append(f"{sp.parent.name}: missing name/description frontmatter")
    return issues


def _fts_rank_skills(docs: dict[str, str], goal: str, limit: int) -> list[str]:
    toks = re.findall(r"[a-z0-9]{2,}", goal.lower())
    if not toks:
        return []
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute(
            "CREATE VIRTUAL TABLE s_fts USING fts5(name, body, tokenize='porter unicode61')"
        )
        for name, body in docs.items():
            conn.execute("INSERT INTO s_fts (name, body) VALUES (?, ?)", (name, body))
        fq = " OR ".join(f'"{t}"' for t in toks[:12])
        try:
            rows = conn.execute(
                "SELECT name FROM s_fts WHERE s_fts MATCH ? ORDER BY bm25(s_fts, 3.0, 1.0) LIMIT ?",
                (fq, limit),
            ).fetchall()
            return [r[0] for r in rows]
        except sqlite3.OperationalError:
            return []


def select_skills(
    goal: str, limit: int = 3, preferred: tuple[str, ...] | list[str] = ()
) -> list[str]:
    """Select at most `limit` focused SKILL.md playbooks using FTS5 BM25 + agent defaults."""
    sroot = Path(__file__).resolve().parent.parent / "skills"
    if not sroot.is_dir():
        return []
    docs = {
        sp.parent.name: sp.read_text(encoding="utf-8", errors="ignore").strip()
        for sp in sorted(sroot.glob("*/SKILL.md"))
    }
    if not docs:
        return []
    picks = _fts_rank_skills(docs, goal, limit)
    for p in preferred:
        if p in docs and p not in picks and len(picks) < limit:
            picks.append(p)
    if not picks:
        defaults: tuple[str, ...] = ("tdd-blueprint", "debugging", "review-diff")
        picks = [k for k in defaults if k in docs][:limit]
    return [f"### Skill: {name}\n{docs[name]}" for name in picks[:limit]]


def discover_target_files(wt_dir: Path, goal: str, max_files: int = 4) -> list[str]:
    """Lightweight read-only rg scout locating candidate target files before context_slice."""
    if not shutil.which("rg"):
        return []
    toks = [
        t
        for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", goal)
        if t.lower() not in {"the", "and", "for", "with", "add", "fix", "test", "make"}
    ][:4]
    found: list[str] = []
    for tok in toks:
        p = subprocess.run(
            [
                "rg",
                "-l",
                "--glob",
                "!.git",
                "--glob",
                "!.workrig",
                "--",
                tok,
                str(wt_dir),
            ],
            check=False,
            text=True,
            capture_output=True,
        )
        for ln in p.stdout.splitlines():
            rel = str(Path(ln).resolve().relative_to(wt_dir.resolve()))
            if rel not in found:
                found.append(rel)
            if len(found) >= max_files:
                return found
    return found
