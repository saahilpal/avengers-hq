"""MCP & Tool Registry: inventory, health check, on-demand schema loading, role filtering, and retry/backoff/fallback."""

import hashlib
import json
import os
import shutil
import subprocess
import time
from collections.abc import Callable
from typing import Any

from .contracts import ToolResult, resolve_state_dir, sign_payload
from .quarantine import BIDI_ZW_RE, INJECTION_RE, wrap_untrusted_data

MCP_PURPOSE = {
    "context7": "Up-to-date library documentation lookup (resolve-library-id, query-docs)",
    "StitchMCP": "UI screen generation, design systems, and variant editing",
    "data-agent-kit": "Editor/GCP context and chart rendering",
    "data-agent-kit-plugin_dak-notebook": "Jupyter notebook cell manipulation",
    "notebooks": "Jupyter notebook cell read/write",
    "rea": "Reverse engineering and binary/JS/Swift analysis",
    "scientific-literature_citations_viewer_mcp": "Scientific citation audit viewer",
    "scientific-literature_dataset_viewer": "Dataset evaluation progress and run viewer",
    "visualization": "Chart rendering",
}

_ALL_CORE_TOOLS = set(MCP_PURPOSE.keys()) | {
    "research_crawl",
    "ruff",
    "unittest",
    "git",
    "jarvis-lite",
    "avengers",
}

ROLE_ALLOWED_SERVERS = {
    "cap": _ALL_CORE_TOOLS,
    "fury": {
        "context7",
        "research_crawl",
        "scientific-literature_citations_viewer_mcp",
        "git",
        "avengers",
    },
    "stark": _ALL_CORE_TOOLS,
    "thor": {
        "context7",
        "notebooks",
        "data-agent-kit-plugin_dak-notebook",
        "ruff",
        "unittest",
        "git",
        "avengers",
    },
    "loki": {"context7", "git", "unittest", "avengers"},
    "widow": {"context7", "git", "rea", "avengers"},
    "punisher": {"context7", "git", "rea", "avengers"},
    "hulk": {"context7", "ruff", "unittest", "git", "avengers"},
    "spiderman": {
        "context7",
        "scientific-literature_citations_viewer_mcp",
        "scientific-literature_dataset_viewer",
        "research_crawl",
        "avengers",
    },
    "strange": {
        "context7",
        "scientific-literature_citations_viewer_mcp",
        "research_crawl",
        "avengers",
    },
    "shuri": {"StitchMCP", "visualization", "context7", "git", "avengers"},
    "wanda": {"StitchMCP", "visualization", "context7", "git", "avengers"},
    "vision": {"context7", "git", "scientific-literature_dataset_viewer", "avengers"},
    "xavier": {"context7", "git", "jarvis-lite", "avengers"},
    "wong": {"context7", "git", "avengers"},
    "daredevil": {"context7", "ruff", "unittest", "git", "avengers"},
    "hawkeye": {
        "context7",
        "ruff",
        "unittest",
        "git",
        "scientific-literature_dataset_viewer",
        "avengers",
    },
    "panther": {"context7", "git", "rea", "avengers"},
}


def inventory_mcp(repo_root: str, mcp_dir: str | None = None) -> ToolResult:
    """Discover connected MCP servers without loading full tool schemas into context."""
    base = mcp_dir or os.path.expanduser("~/.gemini/antigravity-cli/mcp")
    servers: dict[str, dict[str, Any]] = {}
    if os.path.isdir(base):
        for sname in sorted(os.listdir(base)):
            sdir = os.path.join(base, sname)
            if not os.path.isdir(sdir):
                continue
            tools = sorted(
                fn[:-5]
                for fn in os.listdir(sdir)
                if fn.endswith(".json") and not fn.startswith(".")
            )
            servers[sname] = {
                "source": "antigravity-mcp",
                "purpose": MCP_PURPOSE.get(sname, "Connected MCP server"),
                "tools": tools,
            }

    repo_mcp = os.path.join(repo_root, ".mcp.json")
    if os.path.isfile(repo_mcp) and not os.path.islink(repo_mcp):
        try:
            with open(repo_mcp, encoding="utf-8") as f:
                data = json.load(f)
            for sname in sorted((data.get("mcpServers") or {}).keys()):
                servers[sname] = {
                    "source": ".mcp.json",
                    "purpose": "Repo-configured MCP server",
                    "tools": ["dynamic"],
                }
        except (OSError, json.JSONDecodeError):
            pass

    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    inv_path = os.path.join(state_dir, "mcp_inventory.json")
    with open(inv_path, "w", encoding="utf-8") as f:
        json.dump({"servers": servers}, f, indent=2)
    return ToolResult(
        ok=True,
        data={"servers": servers, "count": len(servers), "inventory_path": inv_path},
    )


def health_check_mcp(repo_root: str, mcp_dir: str | None = None) -> ToolResult:
    base = mcp_dir or os.path.expanduser("~/.gemini/antigravity-cli/mcp")
    inv = inventory_mcp(repo_root, mcp_dir=base)
    servers = (inv.data or {}).get("servers", {})
    report = {}
    for sname, info in servers.items():
        sdir = os.path.join(base, sname)
        issues = []
        if os.path.isdir(sdir):
            for t in info.get("tools", []):
                tp = os.path.join(sdir, f"{t}.json")
                try:
                    with open(tp, encoding="utf-8") as f:
                        raw = f.read()
                    if BIDI_ZW_RE.search(raw):
                        issues.append(f"{t}: bidi/zero-width unicode")
                    json.loads(raw)
                except (OSError, json.JSONDecodeError) as exc:
                    issues.append(f"{t}: invalid json ({exc})")
        report[sname] = {
            "status": "healthy" if not issues else "unhealthy",
            "issues": issues,
            "tool_count": len(info.get("tools", [])),
        }
    builtins = {
        t: bool(shutil.which(t)) for t in ("git", "python3", "ruff", "ollama", "codex")
    }
    return ToolResult(ok=True, data={"mcp": report, "builtins": builtins})


def load_tool_on_demand(
    server: str, tool: str, hero: str = "cap", mcp_dir: str | None = None
) -> ToolResult:
    """Load a single MCP tool schema on demand, enforcing role-based access and injection checks."""
    h = hero.lower()
    allowed = ROLE_ALLOWED_SERVERS.get(h, {"context7"})
    if server not in allowed:
        return ToolResult(
            ok=False,
            error_code="TOOL_ROLE_DENIED",
            data=f"Hero '{hero}' is not allowed to load '{server}'. Allowed: {sorted(allowed)}",
        )
    base = mcp_dir or os.path.expanduser("~/.gemini/antigravity-cli/mcp")
    tpath = os.path.join(base, server, f"{tool}.json")
    if not os.path.isfile(tpath):
        return ToolResult(
            ok=False, error_code="TOOL_NOT_FOUND", data=f"{server}/{tool}"
        )
    with open(tpath, encoding="utf-8") as f:
        raw = f.read()
    if BIDI_ZW_RE.search(raw) or INJECTION_RE.search(raw):
        return ToolResult(
            ok=False,
            error_code="MCP_SCHEMA_POISONED",
            data=f"Suspicious instruction/unicode detected in {server}/{tool}",
        )
    schema = json.loads(raw)
    sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    return ToolResult(
        ok=True, data={"server": server, "tool": tool, "sha256": sha, "schema": schema}
    )


def call_stdio_mcp(
    command: list[str],
    tool_name: str,
    arguments: dict[str, Any],
    timeout_s: int = 20,
) -> ToolResult:
    """Zero-dependency Python stdlib JSON-RPC 2.0 stdio MCP client with CaMeL output wrapping."""
    reqs = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "avengers-hq", "version": "1.0"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        },
    ]
    stdin_payload = "\n".join(json.dumps(r) for r in reqs) + "\n"
    try:
        proc = subprocess.run(
            command,
            input=stdin_payload,
            text=True,
            capture_output=True,
            timeout=timeout_s,
            check=False,
            start_new_session=True,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return ToolResult(
            ok=False, error_code="MCP_CALL_FAILED", retryable=True, data=str(exc)
        )
    if proc.returncode != 0 and not proc.stdout.strip():
        return ToolResult(
            ok=False, error_code="MCP_CALL_FAILED", data=proc.stderr[:400]
        )
    for line in reversed(proc.stdout.splitlines()):
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if msg.get("id") == 2:
            if "error" in msg:
                return ToolResult(
                    ok=False, error_code="MCP_RPC_ERROR", data=msg["error"]
                )
            wrapped = wrap_untrusted_data(
                f"mcp:{tool_name}", json.dumps(msg.get("result"))
            )
            return ToolResult(
                ok=True,
                data={"result": msg.get("result"), "wrapped": wrapped["wrapped_text"]},
            )
    return ToolResult(ok=False, error_code="MCP_NO_RESPONSE", data=proc.stdout[:400])


def pin_mcp_schemas(repo_root: str, mcp_dir: str | None = None) -> ToolResult:
    """Compute and HMAC-sign .hq/.mcp-lock.json across discovered MCP tool schemas."""
    inv = inventory_mcp(repo_root, mcp_dir=mcp_dir)
    base = mcp_dir or os.path.expanduser("~/.gemini/antigravity-cli/mcp")
    pins: dict[str, dict[str, str]] = {}
    for sname, info in (inv.data or {}).get("servers", {}).items():
        sdir = os.path.join(base, sname)
        if not os.path.isdir(sdir):
            continue
        pins[sname] = {}
        for t in info.get("tools", []):
            tp = os.path.join(sdir, f"{t}.json")
            if os.path.isfile(tp):
                with open(tp, "rb") as f:
                    pins[sname][t] = hashlib.sha256(f.read()).hexdigest()
    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    lock_p = os.path.join(state_dir, ".mcp-lock.json")
    signed = sign_payload({"pins": pins})
    with open(lock_p, "w", encoding="utf-8") as f:
        json.dump(signed, f, indent=2)
    return ToolResult(ok=True, data={"lock_path": lock_p, "servers": len(pins)})


def call_with_resilience(
    fn: Callable[[], Any],
    fallback_fn: Callable[[], Any] | None = None,
    max_retries: int = 2,
    backoff_s: float = 0.05,
) -> ToolResult:
    """Execute a tool call with retries + exponential backoff + fallback."""
    last_err = None
    for attempt in range(max_retries + 1):
        try:
            res = fn()
            return ToolResult(
                ok=True,
                data={"result": res, "attempts": attempt + 1, "used_fallback": False},
            )
        except (OSError, RuntimeError, TimeoutError, ValueError) as exc:
            last_err = str(exc)
            if attempt < max_retries:
                time.sleep(backoff_s * (2**attempt))
    if fallback_fn is not None:
        try:
            fb = fallback_fn()
            return ToolResult(
                ok=True,
                data={
                    "result": fb,
                    "attempts": max_retries + 1,
                    "used_fallback": True,
                    "primary_error": last_err,
                },
            )
        except (OSError, RuntimeError, TimeoutError, ValueError) as fb_exc:
            return ToolResult(
                ok=False,
                error_code="TOOL_AND_FALLBACK_FAILED",
                data={"primary": last_err, "fallback": str(fb_exc)},
            )
    return ToolResult(
        ok=False, error_code="TOOL_CALL_FAILED", retryable=True, data=last_err
    )


def mcp_op(repo_root: str, sub: str, args: list[str], hero: str = "cap") -> ToolResult:
    if sub == "list":
        return inventory_mcp(repo_root)
    if sub == "health":
        return health_check_mcp(repo_root)
    if sub == "load":
        if len(args) < 2:
            return ToolResult(
                ok=False,
                error_code="INVALID_ARGS",
                data="Usage: mcp load <server> <tool>",
            )
        return load_tool_on_demand(args[0], args[1], hero=hero)
    return ToolResult(ok=False, error_code="UNKNOWN_SUBCMD", data=sub)
