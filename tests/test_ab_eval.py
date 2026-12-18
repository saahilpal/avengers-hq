from __future__ import annotations

import unittest

from workrig.ab_eval import EvalResult, compare
from workrig.evals import load_tasks


class ABEvalTests(unittest.TestCase):
    def test_winner_requires_quality_and_cost_gate(self) -> None:
        tasks = load_tasks()
        single = lambda _: EvalResult(True, 1.0)
        conductor = lambda _: EvalResult(True, 1.05)
        result = compare(tasks, single, conductor)
        self.assertEqual(set(result["winners"].values()), {"single"})

        conductor_better = lambda _: EvalResult(True, 1.0)
        result = compare(tasks, lambda task: EvalResult(task.category != "feature", 1.0), conductor_better)
        self.assertEqual(result["winners"]["feature"], "conductor")


if __name__ == "__main__":
    unittest.main()
