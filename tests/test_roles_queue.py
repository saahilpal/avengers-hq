from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from workrig.queue import checkpoint, claim, enqueue, finish
from workrig.roles import validate_handoff
from workrig.tools import ToolError


class RolesQueueTests(unittest.TestCase):
    def test_core_handoff_contracts(self) -> None:
        validate_handoff("router", {"agent": "security", "confidence": 0.9})
        with self.assertRaises(ToolError):
            validate_handoff("executor", {"status": "bad"})

    def test_queue_claim_checkpoint_and_finish(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            task_id = enqueue(root, "do work", {"kind": "eval"})
            task = claim(root)
            self.assertEqual(task["task_id"], task_id)
            self.assertTrue(checkpoint(root, task_id, {"phase": "verify"}))
            self.assertTrue(finish(root, task_id, "passed"))
            self.assertIsNone(claim(root))


if __name__ == "__main__":
    unittest.main()
