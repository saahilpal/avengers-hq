"""Small typed tool runtime: validation, permissions, retries, and bounded parallelism."""

from __future__ import annotations

import os
import shlex
import subprocess
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ToolError(RuntimeError):
    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code, self.message, self.retryable = code, message, retryable

    def as_dict(self) -> dict[str, Any]:
        return {"ok": False, "error": {"code": self.code, "message": self.message}}


@dataclass(frozen=True)
class ToolSpec:
    name: str
    schema: dict[str, Any]
    handler: Callable[[dict[str, Any]], Any]
    permissions: frozenset[str] = frozenset()
    timeout_s: float = 30.0
    retries: int = 0


def validate_json(value: Any, schema: dict[str, Any], path: str = "$") -> None:
    """Validate the JSON-schema subset needed by local tools."""
    kind = schema.get("type")
    valid = {
        "object": isinstance(value, dict),
        "array": isinstance(value, list),
        "string": isinstance(value, str),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "number": isinstance(value, (int, float)) and not isinstance(value, bool),
        "boolean": isinstance(value, bool),
        "null": value is None,
    }
    if kind and not valid.get(kind, True):
        raise ToolError("INVALID_INPUT", f"{path} must be {kind}")
    if "enum" in schema and value not in schema["enum"]:
        raise ToolError("INVALID_INPUT", f"{path} is not an allowed value")
    if isinstance(value, dict):
        required = schema.get("required", [])
        missing = [key for key in required if key not in value]
        if missing:
            raise ToolError("INVALID_INPUT", f"missing required fields: {missing}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            unknown = sorted(set(value) - set(props))
            if unknown:
                raise ToolError("INVALID_INPUT", f"unknown fields: {unknown}")
        for key, child in props.items():
            if key in value:
                validate_json(value[key], child, f"{path}.{key}")
    if isinstance(value, list) and "items" in schema:
        for index, child in enumerate(value):
            validate_json(child, schema["items"], f"{path}[{index}]")


class ToolRegistry:
    def __init__(self, allowed_permissions: set[str] | None = None) -> None:
        self.allowed_permissions = allowed_permissions or {"read"}
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ToolError("DUPLICATE_TOOL", spec.name)
        self._tools[spec.name] = spec

    def describe(self) -> list[dict[str, Any]]:
        return [
            {"name": s.name, "schema": s.schema, "permissions": sorted(s.permissions)}
            for s in self._tools.values()
        ]

    def call(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        spec = self._tools.get(name)
        if not spec:
            return ToolError("UNKNOWN_TOOL", name).as_dict()
        denied = sorted(spec.permissions - self.allowed_permissions)
        if denied:
            return ToolError("PERMISSION_DENIED", f"requires {denied}").as_dict()
        try:
            validate_json(args, spec.schema)
            for attempt in range(spec.retries + 1):
                try:
                    return {"ok": True, "result": spec.handler(args)}
                except ToolError as exc:
                    if not exc.retryable or attempt >= spec.retries:
                        return exc.as_dict()
                    time.sleep(min(0.25 * (2**attempt), 2.0))
        except ToolError as exc:
            return exc.as_dict()
        except (OSError, ValueError, TypeError) as exc:
            return ToolError("TOOL_FAILED", str(exc), retryable=False).as_dict()
        return ToolError("TOOL_FAILED", "exhausted retries").as_dict()

    def call_many(self, calls: list[tuple[str, dict[str, Any]]], workers: int = 4) -> list[dict[str, Any]]:
        if len(calls) < 2:
            return [self.call(*calls[0])] if calls else []
        with ThreadPoolExecutor(max_workers=max(1, min(workers, len(calls)))) as pool:
            return list(pool.map(lambda call: self.call(*call), calls))


def sandboxed_shell(workspace: Path, command: str, timeout_s: float = 10.0) -> dict[str, Any]:
    """Run an argv-only command inside the workspace with a scrubbed environment."""
    try:
        argv = shlex.split(command)
    except ValueError as exc:
        return ToolError("INVALID_INPUT", str(exc)).as_dict()
    if not argv or any(token in {";", "&&", "||", "|", ">", "<", "`"} for token in argv):
        return ToolError("INVALID_INPUT", "shell metacharacters are not allowed").as_dict()
    root = workspace.resolve()
    env = {key: os.environ[key] for key in ("PATH", "LANG", "LC_ALL", "TMPDIR") if key in os.environ}
    try:
        proc = subprocess.run(argv, check=False, cwd=root, env=env, capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return ToolError("TIMEOUT", f"command exceeded {timeout_s}s", retryable=True).as_dict()
    return {"ok": proc.returncode == 0, "result": {"returncode": proc.returncode, "stdout": proc.stdout[-4000:], "stderr": proc.stderr[-4000:]}}


def _safe_path(workspace: Path, relative: str) -> Path:
    root = workspace.resolve()
    target = (root / relative).resolve()
    if target != root and root not in target.parents:
        raise ToolError("PATH_DENIED", relative)
    return target


def default_registry(workspace: Path, allowed_permissions: set[str] | None = None) -> ToolRegistry:
    registry = ToolRegistry(allowed_permissions or {"read", "write"})
    registry.register(ToolSpec("read_file", {"type": "object", "required": ["path"], "additionalProperties": False, "properties": {"path": {"type": "string"}}}, lambda a: _safe_path(workspace, a["path"]).read_text(encoding="utf-8"), frozenset({"read"})))
    registry.register(ToolSpec("shell", {"type": "object", "required": ["command"], "additionalProperties": False, "properties": {"command": {"type": "string"}}}, lambda a: sandboxed_shell(workspace, a["command"]), frozenset({"read", "write"}), timeout_s=10))
    return registry

