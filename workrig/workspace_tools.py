"""Workspace file/search/hashline tools for ToolRegistry."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from fnmatch import fnmatch
from pathlib import Path
from typing import Any


def safe_path(
    workspace: Path,
    relative: str,
    *,
    deny_globs: tuple[str, ...] = (),
    protected_paths: set[str] | None = None,
    for_write: bool = False,
) -> Path:
    from .tools import ToolError

    root = workspace.resolve()
    target = (root / relative).resolve()
    if target != root and root not in target.parents:
        raise ToolError("PATH_DENIED", relative)
    rel = target.relative_to(root).as_posix()
    if any(fnmatch(rel, g) or fnmatch(target.name, g) for g in deny_globs):
        raise ToolError("POLICY_DENIED", f"hard-denied path: {rel}")
    if for_write and protected_paths and rel in protected_paths:
        raise ToolError("PROTECTED_TEST", f"cannot modify protected test: {rel}")
    return target


def line_hash(line: str) -> str:
    return hashlib.sha1(line.encode("utf-8", errors="ignore")).hexdigest()[:3]


def format_hashline(text: str, start_line: int = 1, end_line: int | None = None) -> str:
    lines = text.splitlines()
    lo = max(1, start_line)
    hi = (
        min(len(lines), end_line) if end_line is not None else min(len(lines), lo + 199)
    )
    return "\n".join(
        f"{i}:{line_hash(lines[i - 1])}|{lines[i - 1]}" for i in range(lo, hi + 1)
    )


def apply_hashline_edit(
    path: Path,
    start_line: int,
    end_line: int,
    expected_hashes: list[str],
    replacement: str,
) -> dict[str, Any]:
    from .tools import ToolError

    if not path.is_file():
        raise ToolError("NOT_FOUND", f"file not found: {path.name}")
    lines = path.read_text(encoding="utf-8").splitlines()
    if start_line < 1 or end_line < start_line or end_line > len(lines):
        raise ToolError(
            "INVALID_RANGE",
            f"range {start_line}-{end_line} out of bounds (1-{len(lines)})",
        )
    actual = [line_hash(lines[i - 1]) for i in range(start_line, end_line + 1)]
    if expected_hashes and actual != expected_hashes:
        raise ToolError(
            "HASH_MISMATCH",
            f"stale hashes: expected {expected_hashes}, actual {actual}",
        )
    rep_lines = replacement.splitlines() if replacement else []
    updated = lines[: start_line - 1] + rep_lines + lines[end_line:]
    path.write_text("\n".join(updated) + ("\n" if updated else ""), encoding="utf-8")
    return {
        "path": path.name,
        "replaced_lines": end_line - start_line + 1,
        "new_line_count": len(updated),
    }


def list_files(workspace: Path, subdir: str = ".", limit: int = 100) -> list[str]:
    base = safe_path(workspace, subdir)
    if not base.is_dir():
        return []
    root = workspace.resolve()
    out: list[str] = []
    for p in sorted(base.rglob("*")):
        if not p.is_file():
            continue
        if any(
            part in {".git", ".workrig", ".worktrees", "__pycache__", "node_modules"}
            for part in p.parts
        ):
            continue
        out.append(p.resolve().relative_to(root).as_posix())
        if len(out) >= limit:
            break
    return out


def rg_search(workspace: Path, pattern: str, max_hits: int = 30) -> list[str]:
    if not shutil.which("rg"):
        return []
    p = subprocess.run(
        [
            "rg",
            "-n",
            "--no-heading",
            "--max-count",
            str(max_hits),
            "--glob",
            "!.git",
            "--glob",
            "!.workrig",
            "--",
            pattern,
            str(workspace.resolve()),
        ],
        check=False,
        text=True,
        capture_output=True,
        timeout=10,
    )
    root = workspace.resolve()
    hits: list[str] = []
    for ln in p.stdout.splitlines()[:max_hits]:
        parts = ln.split(":", 2)
        if len(parts) == 3:
            try:
                hits.append(
                    f"{Path(parts[0]).resolve().relative_to(root).as_posix()}:{parts[1]}:{parts[2][:160]}"
                )
            except ValueError:
                continue
    return hits
