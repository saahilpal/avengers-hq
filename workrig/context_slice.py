"""Zero-token-index context slicing: target -> types -> callers -> tests (150-400 lines)."""

from __future__ import annotations

import ast
import importlib.util
import re
import shutil
import subprocess
from pathlib import Path

HAS_TREE_SITTER = bool(importlib.util.find_spec("tree_sitter"))

IGNORE_DIRS = {".git", ".workrig", ".worktrees", ".venv", "node_modules", "__pycache__"}
MIN_LINES = 150
MAX_LINES = 400


def _run_rg(
    repo_root: Path, pattern: str, max_count: int = 40
) -> list[tuple[str, int, str]]:
    if not shutil.which("rg"):
        return []
    cmd = [
        "rg",
        "-n",
        "--no-heading",
        "--max-count",
        str(max_count),
        "--glob",
        "!.git",
        "--glob",
        "!.workrig",
        "--glob",
        "!.worktrees",
        "--glob",
        "!node_modules",
        "--",
        pattern,
        str(repo_root),
    ]
    p = subprocess.run(cmd, check=False, text=True, capture_output=True)
    hits: list[tuple[str, int, str]] = []
    for line in p.stdout.splitlines():
        parts = line.split(":", 2)
        if len(parts) == 3 and parts[1].isdigit():
            rel = str(Path(parts[0]).resolve().relative_to(repo_root.resolve()))
            hits.append((rel, int(parts[1]), parts[2]))
    return hits


def _read_window(path: Path, start: int, end: int) -> list[str]:
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    lo = max(1, start)
    hi = min(len(lines), end)
    return [f"{i}: {lines[i - 1]}" for i in range(lo, hi + 1)]


def _extract_symbols(goal: str) -> list[str]:
    toks = re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", goal)
    stop = {
        "the",
        "and",
        "for",
        "with",
        "from",
        "into",
        "that",
        "this",
        "add",
        "fix",
        "test",
        "make",
    }
    seen: list[str] = []
    for t in toks:
        if t.lower() not in stop and t not in seen:
            seen.append(t)
    return seen[:5]


def _python_type_defs(path: Path) -> list[str]:
    if path.suffix != ".py" or not path.is_file():
        return []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
    except SyntaxError:
        return []
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    out: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            end = min(len(lines), getattr(node, "end_lineno", node.lineno + 10))
            out.append(f"# type {path.name}:{node.lineno}")
            out.extend(
                f"{i}: {lines[i - 1]}"
                for i in range(node.lineno, min(end, node.lineno + 18) + 1)
            )
    return out


def _ast_grep_defs(repo_root: Path, sym: str) -> list[tuple[str, int]]:
    if not shutil.which("ast-grep"):
        return []
    p = subprocess.run(
        [
            "ast-grep",
            "--pattern",
            f"def {sym}($$$)",
            "--lang",
            "python",
            str(repo_root),
        ],
        check=False,
        text=True,
        capture_output=True,
    )
    out: list[tuple[str, int]] = []
    for line in p.stdout.splitlines():
        m = re.match(r"^([^:]+):(\d+):", line)
        if m:
            rel = str(Path(m.group(1)).resolve().relative_to(repo_root.resolve()))
            out.append((rel, int(m.group(2))))
    return out


def _pad_repo_context(
    root: Path, lines: list[str], seen_files: set[Path] | list[Path]
) -> list[str]:
    if len(lines) < MIN_LINES:
        for p in sorted(root.rglob("*.py")):
            if any(part in IGNORE_DIRS for part in p.parts) or p in seen_files:
                continue
            rel_src = str(p.relative_to(root))
            lines.append(f"\n### Repo Context: {rel_src}")
            lines.extend(_read_window(p, 1, max(60, MIN_LINES - len(lines) + 10)))
            if len(lines) >= MIN_LINES:
                break
    return lines


def build_context_slice(
    repo_root: Path, goal: str, target_files: list[str] | None = None
) -> str:
    """Pack target symbol -> type defs -> top 5-8 1-hop callers (±5 lines) -> tests into 150-400 lines."""
    root = repo_root.resolve()
    symbols = _extract_symbols(goal)
    chunks: list[str] = [f"## Context Slice (goal: {goal})"]

    # 1. Target definitions
    seen_files: list[Path] = []
    for tf in target_files or []:
        p = (root / tf).resolve()
        if p.is_file() and p not in seen_files:
            seen_files.append(p)
            chunks.append(f"\n### Target: {tf}")
            chunks.extend(_read_window(p, 1, 80))

    for sym in symbols:
        for rel, ln in _ast_grep_defs(root, sym)[:2]:
            p = root / rel
            if p not in seen_files:
                seen_files.append(p)
            chunks.append(f"\n### Def: {rel}:{ln} ({sym})")
            chunks.extend(_read_window(p, max(1, ln - 5), ln + 35))

    # 2. Type definitions in touched files
    for p in seen_files[:3]:
        tdefs = _python_type_defs(p)
        if tdefs:
            chunks.append(f"\n### Types: {p.relative_to(root)}")
            chunks.extend(tdefs[:50])

    # 3. Top 5-8 1-hop callers (±5 lines)
    caller_count = 0
    for sym in symbols[:3]:
        for rel, ln, _ in _run_rg(root, rf"\b{re.escape(sym)}\b", max_count=20):
            if rel.startswith("tests/") or "test_" in rel:
                continue
            chunks.append(f"\n### Caller: {rel}:{ln} ({sym})")
            chunks.extend(_read_window(root / rel, ln - 5, ln + 5))
            caller_count += 1
            if caller_count >= 8:
                break
        if caller_count >= 8:
            break

    # 4. Matching tests
    for p in sorted(root.rglob("test_*.py"))[:3]:
        if any(part in IGNORE_DIRS for part in p.parts):
            continue
        rel_test = str(p.relative_to(root))
        chunks.append(f"\n### Test: {rel_test}")
        chunks.extend(_read_window(p, 1, 45))

    lines = _pad_repo_context(root, "\n".join(chunks).splitlines(), seen_files)
    return "\n".join(lines[:MAX_LINES])
