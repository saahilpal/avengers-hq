from __future__ import annotations

import unittest
from pathlib import Path

from workrig.skill_audit import approved, audit_skills


class SkillAuditTests(unittest.TestCase):
    def test_existing_skills_are_discoverable_and_unprovenanced(self) -> None:
        audits = audit_skills(Path.cwd())
        self.assertGreaterEqual(len(audits), 30)
        self.assertTrue(all(item.license_status == "unknown" for item in audits))
        self.assertFalse(any(item.duplicate for item in audits))
        self.assertFalse(approved(audits[0]))


if __name__ == "__main__":
    unittest.main()
