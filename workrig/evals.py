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
    accept_py: str = ""


def load_tasks(path: Path | None = None) -> list[EvalTask]:
    raw: Any = json.loads((path or CORPUS_PATH).read_text(encoding="utf-8"))
    if not isinstance(raw, list) or len(raw) < 30:
        raise ValueError("eval corpus must contain at least 30 tasks")
    tasks: list[EvalTask] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict) or not all(
            item.get(key) for key in ("id", "category", "goal", "check")
        ):
            raise ValueError("each eval task requires id, category, goal, and check")
        if item["id"] in seen:
            raise ValueError(f"duplicate eval id: {item['id']}")
        seen.add(item["id"])
        tasks.append(
            EvalTask(
                str(item["id"]),
                str(item["category"]),
                str(item["goal"]),
                str(item["check"]),
                str(item.get("accept_py", "")),
            )
        )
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
    return {
        "passed": result.returncode == 0,
        "stdout": result.stdout[-4000:],
        "stderr": result.stderr[-4000:],
    }


def _init_eval_repo(repo_dir: Path) -> None:
    for cmd in (
        ["git", "init"],
        ["git", "config", "user.email", "eval@workrig.local"],
        ["git", "config", "user.name", "Workrig Eval"],
    ):
        subprocess.run(cmd, cwd=repo_dir, check=True, capture_output=True)
    (repo_dir / "app.py").write_text(
        "def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8"
    )
    (repo_dir / "tests").mkdir(exist_ok=True)
    (repo_dir / "tests" / "test_app.py").write_text(
        "import unittest\n\nfrom app import add\n\n\nclass AppTest(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(1, 2), 3)\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["git", "add", "app.py", "tests/test_app.py"],
        cwd=repo_dir,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "commit", "-m", "init"], cwd=repo_dir, check=True, capture_output=True
    )


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, round((pct / 100.0) * (len(ordered) - 1))))
    return round(ordered[idx], 3)


def _verify_acceptance(worktree: str, task: EvalTask) -> bool:
    if not task.accept_py:
        return True
    p = subprocess.run(
        ["python3", "-B", "-c", task.accept_py],
        cwd=worktree,
        check=False,
        capture_output=True,
        text=True,
    )
    return p.returncode == 0


def _run_single_eval(
    task: EvalTask, cli: str, runner_override: Any
) -> tuple[dict[str, Any], int, int]:
    import tempfile
    import time

    from .blackboard import list_events
    from .orchestrator import orchestrate_run

    tokens = 0
    provider_events = 0
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td)
        _init_eval_repo(repo)
        t0 = time.time()
        res = orchestrate_run(repo, task.goal, cli=cli, runner_override=runner_override)
        elapsed = round(time.time() - t0, 3)
        for ev in list_events(repo, res["run_id"]):
            if ev["phase"] == "model_attempt":
                payload = ev["payload"]
                tokens += int(payload.get("tokens", 0))
                if payload.get("measurement_source") == "provider":
                    provider_events += 1
        wt_path = str(res.get("worktree", ""))
        accepted = res["status"] == "PASSED" and (
            not wt_path or _verify_acceptance(wt_path, task)
        )
        return (
            {
                "id": task.id,
                "category": task.category,
                "status": res["status"],
                "passed": accepted,
                "elapsed_s": elapsed,
            },
            tokens,
            provider_events,
        )


def run_eval_suite(
    *,
    cli: str = "auto",
    category: str = "",
    limit: int = 5,
    dry_run: bool = False,
    runner_override: Any = None,
) -> dict[str, Any]:
    """Run a bounded slice of the eval corpus in isolated temp git repos and summarize metrics."""
    tasks = load_tasks()
    if category:
        tasks = [t for t in tasks if t.category == category]
    tasks = tasks[: max(1, limit)]
    if dry_run:
        return {
            "dry_run": True,
            "total": len(tasks),
            "tasks": [
                {"id": t.id, "category": t.category, "check": t.check} for t in tasks
            ],
        }
    results: list[dict[str, Any]] = []
    latencies: list[float] = []
    total_tokens = 0
    provider_events = 0
    for task in tasks:
        row, tok, prov = _run_single_eval(task, cli, runner_override)
        results.append(row)
        latencies.append(float(row["elapsed_s"]))
        total_tokens += tok
        provider_events += prov
    passed = sum(1 for r in results if r["passed"])
    return {
        "dry_run": False,
        "cli": cli,
        "total": len(results),
        "passed": passed,
        "pass_rate": round(passed / len(results), 3) if results else 0.0,
        "p50_latency_s": _percentile(latencies, 50),
        "p95_latency_s": _percentile(latencies, 95),
        "total_tokens": total_tokens,
        "provider_usage_events": provider_events,
        "results": results,
    }
