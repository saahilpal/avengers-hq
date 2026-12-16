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


def _scan_python_slop(path: str, rel: str) -> list[dict]:
    issues = []
    with open(path, encoding="utf-8", errors="ignore") as f:
        txt = f.read()
    try:
        tree = ast.parse(txt)
    except SyntaxError:
        return issues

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
        if (
            isinstance(node, ast.Raise)
            and isinstance(node.exc, ast.Call)
            and isinstance(node.exc.func, ast.Name)
            and node.exc.func.id == "NotImplementedError"
        ):
            issues.append(
                {
                    "kind": "stub_not_implemented",
                    "file": rel,
                    "line": node.lineno,
                    "detail": "NotImplementedError stub",
                }
            )
        if (
            isinstance(node, ast.FunctionDef)
            and len(node.body) == 1
            and isinstance(node.body[0], ast.Pass)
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


def _scan_prompt_slop(repo_root: str) -> list[dict]:
    issues = []
    agents_md = os.path.join(repo_root, "AGENTS.md")
    if os.path.exists(agents_md):
        with open(agents_md, encoding="utf-8") as f:
            lines = f.read().splitlines()
        if len(lines) > 100:
            issues.append(
                {
                    "kind": "prompt_bloat",
                    "file": "AGENTS.md",
                    "line": len(lines),
                    "detail": f"AGENTS.md has {len(lines)} lines (>100)",
                }
            )

    for root, dirs, files in os.walk(repo_root):
        dirs[:] = [
            d
            for d in dirs
            if d not in {".git", ".worktrees", ".synap", "node_modules", "__pycache__"}
        ]
        for fn in files:
            if not fn.endswith(".md"):
                continue
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, repo_root)
            with open(p, encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            low = txt.lower()
            for tell in BANNED_AI_TELLS:
                if tell in low:
                    issues.append(
                        {
                            "kind": "ai_filler_tell",
                            "file": rel,
                            "line": 1,
                            "detail": f"banned phrase: {tell}",
                        }
                    )
    return issues


def _scan_dead_skills(repo_root: str) -> list[dict]:
    state_dir = resolve_state_dir(repo_root)
    metrics_path = os.path.join(state_dir, "metrics.jsonl")
    if not os.path.exists(metrics_path):
        return []
    cutoff = datetime.now(UTC) - timedelta(days=30)
    active = set()
    with open(metrics_path, encoding="utf-8") as f:
        for line in f:
            try:
                evt = json.loads(line)
                if evt.get("skill") and datetime.fromisoformat(evt["ts"]) >= cutoff:
                    active.add(evt["skill"])
            except (json.JSONDecodeError, KeyError, ValueError, TypeError):
                continue
    skills_dir = os.path.join(repo_root, ".agents/skills")
    if not os.path.isdir(skills_dir):
        return []
    issues = []
    for sname in sorted(os.listdir(skills_dir)):
        if sname not in active:
            issues.append(
                {
                    "kind": "unused_skill_30d",
                    "file": f".agents/skills/{sname}",
                    "line": 1,
                    "detail": "0 activations in 30d",
                }
            )
    return issues


def run_deslop(repo_root: str) -> ToolResult:
    findings = []
    for root, dirs, files in os.walk(repo_root):
        dirs[:] = [
            d
            for d in dirs
            if d not in {".git", ".worktrees", ".synap", "node_modules", "__pycache__"}
        ]
        for fn in files:
            if fn.endswith(".py") and fn != "deslop.py":
                p = os.path.join(root, fn)
                findings.extend(_scan_python_slop(p, os.path.relpath(p, repo_root)))
    findings.extend(_scan_prompt_slop(repo_root))
    findings.extend(_scan_dead_skills(repo_root))
    return ToolResult(
        ok=len(findings) == 0,
        data={"slop_count": len(findings), "findings": findings[:50]},
        error_code=None if not findings else "SLOP_DETECTED",
        truncated=len(findings) > 50,
    )
