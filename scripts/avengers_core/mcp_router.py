"""MCP & Tool Registry: inventory, health check, on-demand schema loading, role filtering, and retry/backoff/fallback."""

import json
import os
import shutil
import time
from collections.abc import Callable
from typing import Any

from .contracts import ToolResult, resolve_state_dir
from .quarantine import BIDI_ZW_RE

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

ROLE_ALLOWED_SERVERS = {
    "fury": set(MCP_PURPOSE.keys())
    | {"research_crawl", "synap", "ruff", "pytest", "git", "jarvis-lite"},
    "stark": {"context7", "synap", "rea", "jarvis-lite", "git"},
    "thor": {
        "context7",
        "notebooks",
        "data-agent-kit-plugin_dak-notebook",
        "synap",
        "ruff",
        "pytest",
        "git",
    },
    "loki": {"context7", "synap", "git", "pytest"},
    "widow": {"context7", "synap", "git", "rea"},
    "punisher": {"context7", "synap", "git", "rea"},
    "hulk": {"context7", "synap", "ruff", "pytest", "git"},
    "spiderman": {
        "context7",
        "scientific-literature_citations_viewer_mcp",
        "scientific-literature_dataset_viewer",
        "research_crawl",
    },
    "strange": {
        "context7",
        "scientific-literature_citations_viewer_mcp",
        "research_crawl",
    },
    "cap": {"context7", "synap", "git"},
    "shuri": {"StitchMCP", "visualization", "context7", "synap", "git"},
    "wanda": {"StitchMCP", "visualization", "context7", "synap", "git"},
    "vision": {"context7", "synap", "git", "scientific-literature_dataset_viewer"},
    "xavier": {"context7", "synap", "git", "jarvis-lite"},
    "wong": {"context7", "git"},
    "daredevil": {"context7", "synap", "ruff", "pytest", "git"},
    "hawkeye": {
        "context7",
        "synap",
        "ruff",
        "pytest",
        "git",
        "scientific-literature_dataset_viewer",
    },
    "panther": {"context7", "synap", "git", "rea"},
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
        t: bool(shutil.which(t)) for t in ("git", "python3", "ruff", "synap", "ollama")
    }
    return ToolResult(ok=True, data={"mcp": report, "builtins": builtins})


def load_tool_on_demand(
    server: str, tool: str, hero: str = "fury", mcp_dir: str | None = None
) -> ToolResult:
    """Load a single MCP tool schema on demand, enforcing role-based access."""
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
        schema = json.load(f)
    return ToolResult(ok=True, data={"server": server, "tool": tool, "schema": schema})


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


def mcp_op(repo_root: str, sub: str, args: list[str], hero: str = "fury") -> ToolResult:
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
