from __future__ import annotations

import unittest

from workrig.token_budget import Budget, estimate_tokens, fit_prompt, prune_text


class TokenBudgetTests(unittest.TestCase):
    def test_pruning_preserves_edges_and_budget(self) -> None:
        value = "a" * 1000
        result = prune_text(value, 20)
        self.assertLessEqual(estimate_tokens(result), 25)
        self.assertIn("truncated", result)

    def test_static_prefix_is_preserved(self) -> None:
        result = fit_prompt("STATIC", "dynamic " * 1000, Budget(20, 10))
        self.assertTrue(result.startswith("STATIC\n"))
        self.assertLessEqual(estimate_tokens(result), 21)


if __name__ == "__main__":
    unittest.main()
