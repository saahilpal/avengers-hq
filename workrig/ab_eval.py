"""Equal-budget A/B comparison for single-agent versus Conductor executors."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass

from .evals import EvalTask


@dataclass(frozen=True)
class EvalResult:
    passed: bool
    cost: float


def compare(tasks: list[EvalTask], single: Callable[[EvalTask], EvalResult], conductor: Callable[[EvalTask], EvalResult]) -> dict[str, object]:
    grouped: dict[str, dict[str, list[EvalResult]]] = defaultdict(lambda: {"single": [], "conductor": []})
    for task in tasks:
        grouped[task.category]["single"].append(single(task))
        grouped[task.category]["conductor"].append(conductor(task))
    winners: dict[str, str] = {}
    for category, results in grouped.items():
        metrics = {}
        for name, values in results.items():
            metrics[name] = {"pass_rate": sum(item.passed for item in values) / len(values), "cost": sum(item.cost for item in values)}
        if metrics["conductor"]["pass_rate"] > metrics["single"]["pass_rate"] and metrics["conductor"]["cost"] <= metrics["single"]["cost"] * 1.10:
            winners[category] = "conductor"
        else:
            winners[category] = "single"
    return {"categories": list(grouped), "winners": winners}

