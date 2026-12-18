from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from workrig.blackboard import append_event, list_events


class ObservabilityTests(unittest.TestCase):
    def test_events_are_append_only_and_payload_is_structured(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            append_event(root, "run-1", "model_attempt", "passed", {"tokens": 12})
            append_event(root, "run-1", "verify", "passed", {"source": "deterministic"})

            events = list_events(root, "run-1")
            self.assertEqual([event["phase"] for event in events], ["verify", "model_attempt"])
            self.assertEqual(events[0]["payload"]["source"], "deterministic")
            self.assertEqual(events[1]["payload"]["tokens"], 12)


if __name__ == "__main__":
    unittest.main()
