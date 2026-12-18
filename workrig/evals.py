"""Versioned eval corpus loader and deterministic check runner."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CORPUS_PATH = Path(__file__).resolve().parent.parent / "evals" / "tasks.json"


@dataclass(frozen=True)
class EvalTask:
    id: str
    category: str
    goal: str
    check: str


def load_tasks(path: Path | None = None) -> list[EvalTask]:
    raw: Any = json.loads((path or CORPUS_PATH).read_text(encoding="utf-8"))
    if not isinstance(raw, list) or len(raw) < 30:
        raise ValueError("eval corpus must contain at least 30 tasks")
    tasks: list[EvalTask] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict) or not all(item.get(key) for key in ("id", "category", "goal", "check")):
            raise ValueError("each eval task requires id, category, goal, and check")
        if item["id"] in seen:
            raise ValueError(f"duplicate eval id: {item['id']}")
        seen.add(item["id"])
        tasks.append(EvalTask(str(item["id"]), str(item["category"]), str(item["goal"]), str(item["check"])))
    return tasks


def run_check(worktree: Path, task: EvalTask) -> dict[str, Any]:
    if task.check != "tests":
        return {"passed": False, "error": f"unsupported check: {task.check}"}
    result = subprocess.run(
        ["python3", "-m", "unittest", "discover", "-s", "tests"],
        cwd=worktree,
        check=False,
        capture_output=True,
        text=True,
    )
    return {"passed": result.returncode == 0, "stdout": result.stdout[-4000:], "stderr": result.stderr[-4000:]}

