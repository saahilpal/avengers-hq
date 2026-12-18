from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from workrig.orchestrator import orchestrate_run
from workrig.runner import RunAttempt


class BaselineTruthTests(unittest.TestCase):
    def test_zero_edit_verified_repo_is_not_a_success(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "t@e"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "t"], cwd=root, check=True)
            (root / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
            (root / "tests").mkdir()
            (root / "tests" / "test_app.py").write_text("import unittest\n\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertEqual(1, 1)\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.email=t@e", "-c", "user.name=t", "commit", "-qm", "init"], cwd=root, check=True)

            def failed_runner(**kwargs):
                return RunAttempt(False, kwargs["tier"], kwargs["cli"], kwargs["model"], "", "transport warning", 1, 0.1)

            result = orchestrate_run(root, "Change VALUE", cli="codex", runner_override=failed_runner, internet=False)
            self.assertEqual(result["status"], "FAILED")
            self.assertFalse(result["model_exit_warning"])


if __name__ == "__main__":
    unittest.main()
