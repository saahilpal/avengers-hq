from __future__ import annotations

import unittest

from workrig.evals import load_tasks


class EvalCorpusTests(unittest.TestCase):
    def test_corpus_has_thirty_unique_bounded_tasks(self) -> None:
        tasks = load_tasks()
        self.assertGreaterEqual(len(tasks), 30)
        self.assertEqual(len({task.id for task in tasks}), len(tasks))
        self.assertGreaterEqual(len({task.category for task in tasks}), 8)
        self.assertTrue(all(len(task.goal) < 160 for task in tasks))


if __name__ == "__main__":
    unittest.main()
