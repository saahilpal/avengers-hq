"""Small typed tool runtime: validation, permissions, retries, and bounded parallelism."""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .workspace_tools import (
    apply_hashline_edit,
    format_hashline,
    line_hash,
    list_files,
    rg_search,
    safe_path,
)

__all__ = [
    "ToolError",
    "ToolRegistry",
    "ToolSpec",
    "apply_hashline_edit",
    "default_registry",
    "format_hashline",
    "line_hash",
    "sandboxed_shell",
    "validate_json",
]

_SHELL_META_RE = re.compile(r"[;&|><`$]")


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
        missing = [k for k in schema.get("required", []) if k not in value]
        if missing:
            raise ToolError("INVALID_INPUT", f"missing required fields: {missing}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            unknown = sorted(set(value) - set(props))
            if unknown:
                raise ToolError("INVALID_INPUT", f"unknown fields: {unknown}")
        for k, child in props.items():
            if k in value:
                validate_json(value[k], child, f"{path}.{k}")
    if isinstance(value, list) and "items" in schema:
        for idx, child in enumerate(value):
            validate_json(child, schema["items"], f"{path}[{idx}]")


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

    def call_many(
        self, calls: list[tuple[str, dict[str, Any]]], workers: int = 4
    ) -> list[dict[str, Any]]:
        if len(calls) < 2:
            return [self.call(*calls[0])] if calls else []
        with ThreadPoolExecutor(max_workers=max(1, min(workers, len(calls)))) as pool:
            return list(pool.map(lambda call: self.call(*call), calls))


def sandboxed_shell(
    workspace: Path,
    command: str,
    timeout_s: float = 10.0,
    deny_cmds: tuple[str, ...] = (),
) -> dict[str, Any]:
    if _SHELL_META_RE.search(command):
        raise ToolError("INVALID_INPUT", "shell metacharacters are not allowed")
    norm = re.sub(r"\s+", " ", command).strip()
    if any(d in norm for d in deny_cmds):
        raise ToolError("POLICY_DENIED", f"command matches deny rule: {norm}")
    try:
        argv = shlex.split(command)
    except ValueError as exc:
        raise ToolError("INVALID_INPUT", str(exc)) from exc
    if not argv:
        raise ToolError("INVALID_INPUT", "empty command")
    exe = os.path.basename(argv[0])
    if exe in {"env", "sh", "bash", "zsh", "dash", "ksh", "command", "nohup", "nice"}:
        raise ToolError("POLICY_DENIED", f"wrapper/shell binary not allowed: {exe}")
    if (
        len(argv) >= 2
        and exe.startswith(("python", "perl", "ruby", "node"))
        and any(f in argv[1:] for f in ("-c", "-e"))
    ):
        raise ToolError("POLICY_DENIED", "inline interpreter eval not allowed")
    ws_root = workspace.resolve()
    for arg in argv[1:]:
        if arg.startswith(("~", "/")) and not Path(
            os.path.expanduser(arg)
        ).resolve().is_relative_to(ws_root):
            raise ToolError("PATH_DENIED", f"external path not allowed in shell: {arg}")
    env = {
        k: os.environ[k]
        for k in ("PATH", "LANG", "LC_ALL", "TMPDIR")
        if k in os.environ
    }
    try:
        proc = subprocess.run(
            argv,
            check=False,
            cwd=workspace.resolve(),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired as exc:
        raise ToolError(
            "TIMEOUT", f"command exceeded {timeout_s}s", retryable=True
        ) from exc
    return {
        "returncode": proc.returncode,
        "stdout": proc.stdout[-4000:],
        "stderr": proc.stderr[-4000:],
    }


def default_registry(
    workspace: Path,
    allowed_permissions: set[str] | None = None,
    *,
    protected_tests: list[str] | None = None,
    deny_globs: tuple[str, ...] = (".env", ".env.*", ".workrig/**"),
    deny_cmds: tuple[str, ...] = (
        "--no-verify",
        "git push --force",
        "git reset --hard",
        "rm -rf /",
    ),
) -> ToolRegistry:
    reg = ToolRegistry(allowed_permissions or {"read", "write"})
    prot = set(protected_tests or [])

    def _read(a: dict[str, Any]) -> str:
        txt = safe_path(workspace, a["path"], deny_globs=deny_globs).read_text(
            encoding="utf-8"
        )
        return (
            format_hashline(txt, int(a.get("start_line", 1)), a.get("end_line"))
            if a.get("hashline")
            else txt
        )

    def _write(a: dict[str, Any]) -> dict[str, Any]:
        p = safe_path(
            workspace,
            a["path"],
            deny_globs=deny_globs,
            protected_paths=prot,
            for_write=True,
        )
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(a["content"], encoding="utf-8")
        return {"path": a["path"], "bytes": len(a["content"].encode("utf-8"))}

    def _edit(a: dict[str, Any]) -> dict[str, Any]:
        p = safe_path(
            workspace,
            a["path"],
            deny_globs=deny_globs,
            protected_paths=prot,
            for_write=True,
        )
        return apply_hashline_edit(
            p,
            int(a["start_line"]),
            int(a["end_line"]),
            list(a.get("expected_hashes", [])),
            str(a["replacement"]),
        )

    reg.register(
        ToolSpec(
            "read_file",
            {
                "type": "object",
                "required": ["path"],
                "additionalProperties": False,
                "properties": {
                    "path": {"type": "string"},
                    "hashline": {"type": "boolean"},
                    "start_line": {"type": "integer"},
                    "end_line": {"type": "integer"},
                },
            },
            _read,
            frozenset({"read"}),
        )
    )
    reg.register(
        ToolSpec(
            "write_file",
            {
                "type": "object",
                "required": ["path", "content"],
                "additionalProperties": False,
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
            },
            _write,
            frozenset({"write"}),
        )
    )
    reg.register(
        ToolSpec(
            "hashline_edit",
            {
                "type": "object",
                "required": ["path", "start_line", "end_line", "replacement"],
                "additionalProperties": False,
                "properties": {
                    "path": {"type": "string"},
                    "start_line": {"type": "integer"},
                    "end_line": {"type": "integer"},
                    "expected_hashes": {"type": "array", "items": {"type": "string"}},
                    "replacement": {"type": "string"},
                },
            },
            _edit,
            frozenset({"write"}),
        )
    )
    reg.register(
        ToolSpec(
            "list_files",
            {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "path": {"type": "string"},
                    "limit": {"type": "integer"},
                },
            },
            lambda a: list_files(
                workspace, str(a.get("path", ".")), int(a.get("limit", 100))
            ),
            frozenset({"read"}),
        )
    )
    reg.register(
        ToolSpec(
            "rg_search",
            {
                "type": "object",
                "required": ["pattern"],
                "additionalProperties": False,
                "properties": {
                    "pattern": {"type": "string"},
                    "max_hits": {"type": "integer"},
                },
            },
            lambda a: rg_search(
                workspace, str(a["pattern"]), int(a.get("max_hits", 30))
            ),
            frozenset({"read"}),
        )
    )
    reg.register(
        ToolSpec(
            "shell",
            {
                "type": "object",
                "required": ["command"],
                "additionalProperties": False,
                "properties": {"command": {"type": "string"}},
            },
            lambda a: sandboxed_shell(workspace, a["command"], deny_cmds=deny_cmds),
            frozenset({"read", "write"}),
            timeout_s=10,
        )
    )
    return reg
