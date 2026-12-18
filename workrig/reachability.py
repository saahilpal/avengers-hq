"""Small static checks for dead modules and oversized implementation units."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            parts = node.module.split(".")
            names.add(parts[-1] if parts[0] == "workrig" else parts[0])
        elif isinstance(node, ast.ImportFrom) and node.level and node.names:
            names.update(alias.name.split(".")[0] for alias in node.names)
    return names


def _long_functions(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    return [
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and ((node.end_lineno or node.lineno) - node.lineno + 1) > 50
    ]


def check_reachability(root: Path) -> dict[str, Any]:
    package = root / "workrig"
    files = sorted(package.glob("*.py"))
    names = {path.stem for path in files}
    graph = {
        path.stem: {name for name in _imports(path) if name in names} for path in files
    }
    reachable = {"cli", "panel", "setup_pack", "doctor"}
    changed = True
    while changed:
        changed = False
        for name in tuple(reachable):
            for child in graph.get(name, set()):
                if child not in reachable:
                    reachable.add(child)
                    changed = True
    tested: set[str] = set()
    for path in (root / "tests").glob("test_*.py"):
        tested.update(name for name in _imports(path) if name in names)
    orphaned = sorted(names - reachable - tested - {"__init__"})
    oversized = {
        path.name: _long_functions(path) for path in files if _long_functions(path)
    }
    oversized_files = [
        path.name
        for path in files
        if len(path.read_text(encoding="utf-8").splitlines()) > 400
    ]
    return {
        "orphaned_modules": orphaned,
        "oversized_files": oversized_files,
        "long_functions": oversized,
        "clean": not orphaned and not oversized_files and not oversized,
    }
