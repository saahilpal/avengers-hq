"""Mechanical anti-slop scanner (`avengers de-slop`) across code, prompts, and skills."""

import ast
import json
import os
import re
from datetime import UTC, datetime, timedelta

from .contracts import ToolResult, resolve_state_dir

BANNED_AI_TELLS = (
    "as an ai language model",
    "delve into",
    "rich tapestry",
    "stands as a testament",
    "in conclusion, it is important to note",
)

SKIP_DIRS = {
    ".git",
    ".worktrees",
    ".synap",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    ".hq",
    ".team",
}


def _is_abstract_or_protocol(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for dec in node.decorator_list:
        name = dec.id if isinstance(dec, ast.Name) else getattr(dec, "attr", "")
        if name in {"abstractmethod", "overload"}:
            return True
    return False


def _scan_python_slop(path: str, rel: str) -> list[dict]:
    issues = []
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            txt = f.read()
    except OSError:
        return issues
    try:
        tree = ast.parse(txt)
    except SyntaxError as exc:
        return [
            {
                "kind": "syntax_error",
                "file": rel,
                "line": exc.lineno or 1,
                "detail": str(exc),
            }
        ]

    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            if node.type is None:
                issues.append(
                    {
                        "kind": "broad_except",
                        "file": rel,
                        "line": node.lineno,
                        "detail": "bare except:",
                    }
                )
            elif (
                isinstance(node.type, ast.Name)
                and node.type.id == "Exception"
                and len(node.body) == 1
                and isinstance(node.body[0], ast.Pass)
            ):
                issues.append(
                    {
                        "kind": "silent_except_pass",
                        "file": rel,
                        "line": node.lineno,
                        "detail": "except Exception: pass",
                    }
                )
        if isinstance(node, ast.Raise):
            exc = node.exc
            is_nie = (
                isinstance(exc, ast.Call)
                and isinstance(exc.func, ast.Name)
                and exc.func.id == "NotImplementedError"
            ) or (isinstance(exc, ast.Name) and exc.id == "NotImplementedError")
            if is_nie:
                issues.append(
                    {
                        "kind": "stub_not_implemented",
                        "file": rel,
                        "line": node.lineno,
                        "detail": "NotImplementedError stub",
                    }
                )
        if (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and len(node.body) == 1
            and isinstance(node.body[0], ast.Pass)
            and not _is_abstract_or_protocol(node)
        ):
            issues.append(
                {
                    "kind": "empty_stub_fn",
                    "file": rel,
                    "line": node.lineno,
                    "detail": f"empty function {node.name}",
                }
            )

    for idx, line in enumerate(txt.splitlines(), 1):
        if re.search(r"#\s*(?:TODO|FIXME|XXX)\b", line):
            issues.append(
                {
                    "kind": "todo_placeholder",
                    "file": rel,
                    "line": idx,
                    "detail": line.strip()[:80],
                }
            )
    return issues


def _scan_prompt_slop(repo_root: str) -> tuple[list[dict], list[dict]]:
    blocking: list[dict] = []
    warnings: list[dict] = []
    agents_md = os.path.join(repo_root, "AGENTS.md")
    if os.path.isfile(agents_md) and not os.path.islink(agents_md):
        try:
            with open(agents_md, encoding="utf-8") as f:
                lines = f.read().splitlines()
            if len(lines) > 100:
                warnings.append(
                    {
                        "kind": "prompt_bloat",
                        "file": "AGENTS.md",
                        "line": len(lines),
                        "detail": f"AGENTS.md has {len(lines)} lines (>100)",
                    }
                )
        except OSError:
            pass

    for root, dirs, files in os.walk(repo_root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in files:
            if not fn.endswith(".md"):
                continue
            p = os.path.join(root, fn)
            if os.path.islink(p):
                continue
            rel = os.path.relpath(p, repo_root)
            try:
                with open(p, encoding="utf-8", errors="ignore") as f:
                    low = f.read().lower()
            except OSError:
                continue
            for tell in BANNED_AI_TELLS:
                if tell in low:
                    blocking.append(
                        {
                            "kind": "ai_filler_tell",
                            "file": rel,
                            "line": 1,
                            "detail": f"banned phrase: {tell}",
                        }
                    )
    return blocking, warnings


def _scan_dead_skills(repo_root: str) -> list[dict]:
    state_dir = resolve_state_dir(repo_root)
    metrics_path = os.path.join(state_dir, "skill_selections.jsonl")
    if not os.path.exists(metrics_path):
        return []
    cutoff = datetime.now(UTC) - timedelta(days=30)
    active = set()
    try:
        with open(metrics_path, encoding="utf-8") as f:
            for line in f:
                try:
                    evt = json.loads(line)
                    raw_ts = evt.get("ts")
                    if raw_ts is None:
                        continue
                    dt = (
                        datetime.fromtimestamp(float(raw_ts), tz=UTC)
                        if isinstance(raw_ts, (int, float))
                        else datetime.fromisoformat(str(raw_ts))
                    )
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=UTC)
                    if dt >= cutoff:
                        for s in evt.get("selected", []):
                            active.add(s)
                        if evt.get("skill"):
                            active.add(evt["skill"])
                except (json.JSONDecodeError, KeyError, ValueError, TypeError):
                    continue
    except OSError:
        return []
    skills_dir = os.path.join(repo_root, ".agents/skills")
    if not os.path.isdir(skills_dir):
        return []
    dead = []
    for s in sorted(os.listdir(skills_dir)):
        if os.path.isdir(os.path.join(skills_dir, s)) and s not in active:
            dead.append(
                {
                    "kind": "unused_skill_30d",
                    "file": f".agents/skills/{s}",
                    "line": 1,
                    "detail": f"{s} unused >30d",
                }
            )
    return dead


def run_deslop(repo_root: str) -> ToolResult:
    findings: list[dict] = []
    for root, dirs, files in os.walk(repo_root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in files:
            if fn.endswith(".py"):
                p = os.path.join(root, fn)
                if os.path.islink(p):
                    continue
                findings.extend(_scan_python_slop(p, os.path.relpath(p, repo_root)))

    prompt_block, warnings = _scan_prompt_slop(repo_root)
    findings.extend(prompt_block)
    warnings.extend(_scan_dead_skills(repo_root))
    ok = len(findings) == 0
    return ToolResult(
        ok=ok,
        data={"slop_count": len(findings), "findings": findings, "warnings": warnings},
        error_code=None if ok else "SLOP_DETECTED",
    )
