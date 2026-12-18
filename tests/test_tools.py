from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from workrig.tools import ToolError, ToolRegistry, ToolSpec, default_registry


class ToolLayerTests(unittest.TestCase):
    def test_schema_permissions_structured_errors_and_retry(self) -> None:
        calls = 0

        def flaky(_: dict) -> str:
            nonlocal calls
            calls += 1
            if calls < 2:
                raise ToolError("TEMP", "try again", retryable=True)
            return "ok"

        reg = ToolRegistry({"read"})
        reg.register(ToolSpec("flaky", {"type": "object", "required": ["x"], "properties": {"x": {"type": "integer"}}}, flaky, frozenset({"read"}), retries=1))
        self.assertEqual(reg.call("flaky", {"x": 1}), {"ok": True, "result": "ok"})
        self.assertEqual(reg.call("flaky", {} )["error"]["code"], "INVALID_INPUT")
        self.assertEqual(reg.call("missing", {})["error"]["code"], "UNKNOWN_TOOL")

    def test_parallel_calls_preserve_order_and_permissions(self) -> None:
        reg = ToolRegistry({"read"})
        reg.register(ToolSpec("echo", {"type": "object"}, lambda a: a, frozenset({"read"})))
        reg.register(ToolSpec("write", {"type": "object"}, lambda a: a, frozenset({"write"})))
        result = reg.call_many([("echo", {"n": 1}), ("echo", {"n": 2}), ("write", {})])
        self.assertEqual([item.get("result") for item in result[:2]], [{"n": 1}, {"n": 2}])
        self.assertEqual(result[2]["error"]["code"], "PERMISSION_DENIED")

    def test_shell_and_paths_are_bounded(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "ok.txt").write_text("safe", encoding="utf-8")
            reg = default_registry(root, {"read"})
            self.assertEqual(reg.call("read_file", {"path": "ok.txt"})["result"], "safe")
            self.assertEqual(reg.call("read_file", {"path": "../secret"})["error"]["code"], "PATH_DENIED")
            self.assertEqual(reg.call("shell", {"command": "echo safe"})["error"]["code"], "PERMISSION_DENIED")


if __name__ == "__main__":
    unittest.main()
