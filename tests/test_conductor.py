from __future__ import annotations

import unittest

from workrig.conductor import amplify_goal, conductor_reply, plan_squads


class ConductorTests(unittest.TestCase):
    def test_trivial_goals_skip_amplification_but_complex_goals_do_not(self) -> None:
        self.assertTrue(amplify_goal("fix typo")["skipped"])
        spec = amplify_goal("Research security risks in the MCP adapter")
        self.assertFalse(spec["skipped"])
        self.assertIn("secrets", " ".join(spec["edge_cases"]))
        self.assertEqual(plan_squads(spec, review=True), ["researcher", "security", "executor", "reviewer"])

    def test_conductor_reply_is_at_most_five_lines(self) -> None:
        self.assertLessEqual(len(conductor_reply({"status": "PASSED", "verify": "rc=0"}).splitlines()), 5)


if __name__ == "__main__":
    unittest.main()
