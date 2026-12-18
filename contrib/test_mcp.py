from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from workrig.mcp import MCPClient
from workrig.tools import ToolRegistry

SERVER = r'''
import json, sys
for line in sys.stdin:
    req = json.loads(line)
    if req.get("method") == "initialize":
        result = {"protocolVersion": "2024-11-05", "capabilities": {}, "serverInfo": {"name": "test"}}
    elif req.get("method") == "tools/list":
        result = {"tools": [{"name": "echo", "inputSchema": {"type": "object", "required": ["value"], "properties": {"value": {"type": "string"}}}}]}
    elif req.get("method") == "tools/call":
        result = {"content": [{"type": "text", "text": req["params"]["arguments"]["value"]}]}
    else:
        continue
    print(json.dumps({"jsonrpc": "2.0", "id": req.get("id"), "result": result}), flush=True)
'''


class MCPAdapterTests(unittest.TestCase):
    def test_discovery_and_calls_use_typed_registry(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            script = Path(td) / "server.py"
            script.write_text(SERVER, encoding="utf-8")
            client = MCPClient([sys.executable, "-u", str(script)])
            registry = ToolRegistry({"read"})
            try:
                client.start()
                self.assertEqual(client.register_tools(registry), ["echo"])
                result = registry.call("echo", {"value": "hello"})
                self.assertTrue(result["ok"])
                self.assertEqual(result["result"]["content"][0]["text"], "hello")
                self.assertEqual(registry.call("echo", {})["error"]["code"], "INVALID_INPUT")
            finally:
                client.close()


if __name__ == "__main__":
    unittest.main()
