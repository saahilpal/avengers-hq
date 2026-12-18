"""Small typed tool runtime: validation, permissions, retries, and bounded parallelism."""

from __future__ import annotations

import hashlib
import os
import re
import shlex
import shutil
import subprocess
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from fnmatch import fnmatch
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

    def call_many(
        self, calls: list[tuple[str, dict[str, Any]]], workers: int = 4
    ) -> list[dict[str, Any]]:
        if len(calls) < 2:
            return [self.call(*calls[0])] if calls else []
        with ThreadPoolExecutor(max_workers=max(1, min(workers, len(calls)))) as pool:
            return list(pool.map(lambda call: self.call(*call), calls))


_SHELL_META_RE = re.compile(r"[;&|><`$]")


def sandboxed_shell(
    workspace: Path,
    command: str,
    timeout_s: float = 10.0,
    deny_cmds: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Run an argv-only command inside the workspace with a scrubbed environment."""
    if _SHELL_META_RE.search(command):
        return ToolError(
            "INVALID_INPUT", "shell metacharacters are not allowed"
        ).as_dict()
    norm = re.sub(r"\s+", " ", command).strip()
    if any(d in norm for d in deny_cmds):
        return ToolError(
            "POLICY_DENIED", f"command matches deny rule: {norm}"
        ).as_dict()
    try:
        argv = shlex.split(command)
    except ValueError as exc:
        return ToolError("INVALID_INPUT", str(exc)).as_dict()
    if not argv:
        return ToolError("INVALID_INPUT", "empty command").as_dict()
    root = workspace.resolve()
    env = {
        key: os.environ[key]
        for key in ("PATH", "LANG", "LC_ALL", "TMPDIR")
        if key in os.environ
    }
    try:
        proc = subprocess.run(
            argv,
            check=False,
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return ToolError(
            "TIMEOUT", f"command exceeded {timeout_s}s", retryable=True
        ).as_dict()
    return {
        "ok": proc.returncode == 0,
        "result": {
            "returncode": proc.returncode,
            "stdout": proc.stdout[-4000:],
            "stderr": proc.stderr[-4000:],
        },
    }


def _safe_path(
    workspace: Path,
    relative: str,
    *,
    deny_globs: tuple[str, ...] = (),
    protected_paths: set[str] | None = None,
    for_write: bool = False,
) -> Path:
    root = workspace.resolve()
    target = (root / relative).resolve()
    if target != root and root not in target.parents:
        raise ToolError("PATH_DENIED", relative)
    rel = target.relative_to(root).as_posix()
    if any(fnmatch(rel, g) or fnmatch(target.name, g) for g in deny_globs):
        raise ToolError("POLICY_DENIED", f"hard-denied path: {rel}")
    if for_write and protected_paths and rel in protected_paths:
        raise ToolError("PROTECTED_TEST", f"cannot modify protected test: {rel}")
    return target


def line_hash(line: str) -> str:
    """Short 3-hex-char content tag for hashline edits."""
    return hashlib.sha1(line.encode("utf-8", errors="ignore")).hexdigest()[:3]


def format_hashline(text: str, start_line: int = 1, end_line: int | None = None) -> str:
    lines = text.splitlines()
    lo = max(1, start_line)
    hi = (
        min(len(lines), end_line) if end_line is not None else min(len(lines), lo + 199)
    )
    return "\n".join(
        f"{i}:{line_hash(lines[i - 1])}|{lines[i - 1]}" for i in range(lo, hi + 1)
    )


def apply_hashline_edit(
    path: Path,
    start_line: int,
    end_line: int,
    expected_hashes: list[str],
    replacement: str,
) -> dict[str, Any]:
    """Replace lines [start_line, end_line] only if every line's content hash matches."""
    if not path.is_file():
        raise ToolError("NOT_FOUND", f"file not found: {path.name}")
    lines = path.read_text(encoding="utf-8").splitlines()
    if start_line < 1 or end_line < start_line or end_line > len(lines):
        raise ToolError(
            "INVALID_RANGE",
            f"range {start_line}-{end_line} out of bounds (1-{len(lines)})",
        )
    actual = [line_hash(lines[i - 1]) for i in range(start_line, end_line + 1)]
    if expected_hashes and actual != expected_hashes:
        raise ToolError(
            "HASH_MISMATCH",
            f"stale hashes: expected {expected_hashes}, actual {actual}",
        )
    rep_lines = replacement.splitlines() if replacement else []
    updated = lines[: start_line - 1] + rep_lines + lines[end_line:]
    path.write_text("\n".join(updated) + ("\n" if updated else ""), encoding="utf-8")
    return {
        "path": path.name,
        "replaced_lines": end_line - start_line + 1,
        "new_line_count": len(updated),
    }


def _list_files(workspace: Path, subdir: str = ".", limit: int = 100) -> list[str]:
    base = _safe_path(workspace, subdir)
    if not base.is_dir():
        return []
    root = workspace.resolve()
    out: list[str] = []
    for p in sorted(base.rglob("*")):
        if not p.is_file():
            continue
        rel = p.resolve().relative_to(root).as_posix()
        if any(
            part in {".git", ".workrig", ".worktrees", "__pycache__", "node_modules"}
            for part in p.parts
        ):
            continue
        out.append(rel)
        if len(out) >= limit:
            break
    return out


def _rg_search(workspace: Path, pattern: str, max_hits: int = 30) -> list[str]:
    if not shutil.which("rg"):
        return []
    p = subprocess.run(
        [
            "rg",
            "-n",
            "--no-heading",
            "--max-count",
            str(max_hits),
            "--glob",
            "!.git",
            "--glob",
            "!.workrig",
            "--",
            pattern,
            str(workspace.resolve()),
        ],
        check=False,
        text=True,
        capture_output=True,
        timeout=10,
    )
    root = workspace.resolve()
    hits: list[str] = []
    for ln in p.stdout.splitlines()[:max_hits]:
        parts = ln.split(":", 2)
        if len(parts) == 3:
            try:
                rel = Path(parts[0]).resolve().relative_to(root).as_posix()
                hits.append(f"{rel}:{parts[1]}:{parts[2][:160]}")
            except ValueError:
                continue
    return hits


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
    registry = ToolRegistry(allowed_permissions or {"read", "write"})
    prot = set(protected_tests or [])

    def _read(a: dict[str, Any]) -> str:
        p = _safe_path(workspace, a["path"], deny_globs=deny_globs)
        txt = p.read_text(encoding="utf-8")
        if a.get("hashline"):
            return format_hashline(txt, int(a.get("start_line", 1)), a.get("end_line"))
        return txt

    def _write(a: dict[str, Any]) -> dict[str, Any]:
        p = _safe_path(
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
        p = _safe_path(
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

    registry.register(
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
    registry.register(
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
    registry.register(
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
    registry.register(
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
            lambda a: _list_files(
                workspace, str(a.get("path", ".")), int(a.get("limit", 100))
            ),
            frozenset({"read"}),
        )
    )
    registry.register(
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
            lambda a: _rg_search(
                workspace, str(a["pattern"]), int(a.get("max_hits", 30))
            ),
            frozenset({"read"}),
        )
    )
    registry.register(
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
    return registry
