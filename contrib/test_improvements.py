from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from workrig.improvements import apply_proposal, make_proposal, qualify


class ImprovementTests(unittest.TestCase):
    def test_eval_and_human_gate(self) -> None:
        proposal = qualify(make_proposal("prompt", "diff --git a/a.txt b/a.txt\n", "prompt"), lambda _: True)
        self.assertEqual(apply_proposal(Path.cwd(), proposal)["reason"], "PATCH_INVALID")
        core = qualify(make_proposal("core", "diff --git a/a.txt b/a.txt\n", "core"), lambda _: True)
        self.assertEqual(apply_proposal(Path.cwd(), core)["reason"], "HUMAN_APPROVAL_REQUIRED")

    def test_qualified_patch_applies_in_a_repo(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "a.txt").write_text("old\n", encoding="utf-8")
            subprocess.run(["git", "add", "a.txt"], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.email=t@e", "-c", "user.name=t", "commit", "-qm", "init"], cwd=root, check=True)
            patch = """diff --git a/a.txt b/a.txt\nindex 3367afd..3e75765 100644\n--- a/a.txt\n+++ b/a.txt\n@@ -1 +1 @@\n-old\n+new\n"""
            proposal = qualify(make_proposal("skill", patch, "skill"), lambda _: True)
            self.assertTrue(apply_proposal(root, proposal)["applied"])
            self.assertEqual((root / "a.txt").read_text(encoding="utf-8"), "new\n")


if __name__ == "__main__":
    unittest.main()
