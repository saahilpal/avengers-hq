import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from workrig.blackboard import create_run
from workrig.runner import RunAttempt, run_cascade
from workrig.worktree import create_pre_ref, create_worktree


class FallbackTests(unittest.TestCase):
    def test_two_hangs_switch_provider(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Tester"], cwd=root, check=True)
            (root / "app.py").write_text("x = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "app.py"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)
            (root / "config").mkdir()
            (root / "config" / "model_routes.toml").write_text(
                '[defaults]\ncascade_order=["fast", "frontier"]\nhard_usd_cap=2\n'
                '[tiers.fast]\ncli="agy"\neffort="low"\nmodel="x"\n'
                '[tiers.frontier]\ncli="agy"\neffort="low"\nmodel="x"\n', encoding="utf-8")
            create_run(root, "r", "goal", "auto", "seatbelt", create_pre_ref(root, "r"))
            wt = create_worktree(root, "r", "s")
            calls = []

            def fake(**kwargs):
                calls.append(kwargs["cli"])
                return RunAttempt(False, "", kwargs["cli"], "", "", "hang", 124, 0.1, True)

            with patch("workrig.runner.shutil.which", return_value="/bin/true"):
                attempts = run_cascade(root, wt, "r", "code", lambda **_: "x", runner_override=fake)
            self.assertEqual(calls, ["agy", "agy", "claude"])
            self.assertTrue(any(a.cli == "claude" for a in attempts))
