import tempfile
import unittest
from pathlib import Path

from workrig.reachability import check_reachability


class ReachabilityTests(unittest.TestCase):
    def test_repo_has_no_orphaned_modules(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "workrig"
            package.mkdir()
            (root / "tests").mkdir()
            (package / "cli.py").write_text("from . import panel\n", encoding="utf-8")
            (package / "panel.py").write_text("", encoding="utf-8")
            (package / "dead.py").write_text("", encoding="utf-8")
            self.assertEqual(check_reachability(root)["orphaned_modules"], ["dead"])

    def test_current_tree_meets_reachability_check(self):
        result = check_reachability(Path(__file__).parents[1])
        self.assertFalse(result["orphaned_modules"])
