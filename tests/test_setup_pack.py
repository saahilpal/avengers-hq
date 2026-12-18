from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from workrig.setup_pack import install, remove


class SetupPackTests(unittest.TestCase):
    def test_full_profile_is_diffable_and_removable(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            shutil.copytree(Path(__file__).parents[1] / "agents", root / "agents")
            shutil.copytree(Path(__file__).parents[1] / "skills", root / "skills")
            shutil.copytree(Path(__file__).parents[1] / "config", root / "config")
            target = install(root, "full")
            self.assertTrue((target / "manifest.json").is_file())
            self.assertTrue((target / "claude" / "WORKRIG.md").is_file())
            self.assertTrue((target / "skills" / "tdd-blueprint" / "SKILL.md").is_file())
            self.assertTrue((target / "config" / "policy.toml").is_file())
            self.assertTrue(remove(root, "full"))
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
