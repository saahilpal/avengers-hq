from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from workrig.conductor import resolve_conflict
from workrig.warroom import WarRoom


class WarRoomTests(unittest.TestCase):
    def test_artifacts_handoffs_messages_and_decisions_share_state(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            room = WarRoom(Path(td), "run-1")
            artifact = room.artifact("spec", "conductor", {"goal": "ship"})
            handoff = room.handoff("conductor", "executor", "ship", [artifact], [], "tests pass", "$1")
            message = room.message("executor", "reviewer", "request_review", {"artifact": artifact})
            decision = room.decision("conductor", "ownership", "reject-overlap", {"files": ["a.py"]})
            room.approval("deploy", "production action")
            resolve_conflict(room, ["a.py"], {"winner": "evidence"})
            state = room.state()
            self.assertEqual(len(state["artifacts"]), 1)
            self.assertEqual(state["handoffs"][0]["handoff_id"], handoff)
            self.assertIn(message, {item["message_id"] for item in state["agent_messages"]})
            self.assertIn(decision, {item["decision_id"] for item in state["decisions"]})
            self.assertEqual(state["approvals"][0]["status"], "pending")
            self.assertEqual(len(state["agent_messages"]), 3)
            self.assertEqual(state["decisions"][0]["choice"], "reject-overlap-and-rebase")


if __name__ == "__main__":
    unittest.main()
