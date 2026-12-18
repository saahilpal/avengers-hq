"""Dependency-free MCP stdio adapter backed by the typed tool registry."""

from __future__ import annotations

import json
import subprocess
import threading
from pathlib import Path
from typing import Any

from .tools import ToolError, ToolRegistry, ToolSpec


class MCPClient:
    def __init__(self, command: list[str], *, cwd: Path | None = None, timeout_s: float = 15.0) -> None:
        if not command:
            raise ValueError("MCP command cannot be empty")
        self.command, self.cwd, self.timeout_s = command, cwd, timeout_s
        self.process: subprocess.Popen[str] | None = None
        self._next_id = 0
        self._lock = threading.Lock()

    def start(self) -> None:
        if self.process:
            return
        self.process = subprocess.Popen(
            self.command,
            cwd=str(self.cwd) if self.cwd else None,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self._request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "workrig", "version": "2.0.0"}})
        self._notify("notifications/initialized", {})

    def close(self) -> None:
        if self.process:
            process = self.process
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
            for stream in (process.stdin, process.stdout, process.stderr):
                if stream:
                    stream.close()
            self.process = None

    def _notify(self, method: str, params: dict[str, Any]) -> None:
        if not self.process or not self.process.stdin:
            raise ToolError("MCP_NOT_STARTED", "start the client first")
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method, "params": params}) + "\n")
        self.process.stdin.flush()

    def _request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if not self.process or not self.process.stdin or not self.process.stdout:
                raise ToolError("MCP_NOT_STARTED", "start the client first")
            self._next_id += 1
            request = {"jsonrpc": "2.0", "id": self._next_id, "method": method, "params": params}
            self.process.stdin.write(json.dumps(request) + "\n")
            self.process.stdin.flush()
            line = self.process.stdout.readline()
            if not line:
                raise ToolError("MCP_EOF", "MCP server closed stdout", retryable=True)
            try:
                response = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ToolError("MCP_PROTOCOL", str(exc)) from exc
            if "error" in response:
                error = response["error"]
                raise ToolError("MCP_ERROR", str(error))
            return response.get("result", {})

    def list_tools(self) -> list[dict[str, Any]]:
        return list(self._request("tools/list", {}).get("tools", []))

    def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        result = self._request("tools/call", {"name": name, "arguments": arguments})
        if result.get("isError"):
            raise ToolError("MCP_TOOL_ERROR", str(result.get("content", [])), retryable=False)
        return result

    def register_tools(self, registry: ToolRegistry, permissions: frozenset[str] = frozenset({"read"})) -> list[str]:
        registered: list[str] = []
        for tool in self.list_tools():
            name = str(tool.get("name", ""))
            if not name:
                continue
            schema = tool.get("inputSchema") or {"type": "object"}
            registry.register(ToolSpec(name, schema, self._handler(name), permissions, retries=1))
            registered.append(name)
        return registered

    def _handler(self, name: str):
        def call(arguments: dict[str, Any]) -> Any:
            return self.call_tool(name, arguments)

        return call

