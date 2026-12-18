from __future__ import annotations

import unittest

from workrig.acceptance import accepts, required_identifiers


class AcceptanceTests(unittest.TestCase):
    def test_zero_or_unrelated_diffs_fail(self) -> None:
        self.assertEqual(required_identifiers("Add subtract(a, b)"), ["subtract"])
        self.assertFalse(accepts("Add subtract(a, b)", "+def add(a,b):", 4))
        self.assertFalse(accepts("Add subtract(a, b)", "", 0))
        self.assertTrue(accepts("Add subtract(a, b)", "+def subtract(a,b):", 4))


if __name__ == "__main__":
    unittest.main()
