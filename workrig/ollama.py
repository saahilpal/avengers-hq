"""Local Ollama HTTP adapter with ToolRegistry tool-calling, circuit breaker, and real token usage."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .policy_hook import load_policy
from .tools import ToolRegistry, default_registry

DEFAULT_OLLAMA_HOST = "http://127.0.0.1:11434"


def ollama_host() -> str:
    return os.environ.get("OLLAMA_HOST", DEFAULT_OLLAMA_HOST).rstrip("/")


def list_models(host: str | None = None, timeout_s: float = 3.0) -> list[str]:
    """Return installed non-embedding Ollama model names, or [] if unreachable."""
    url = f"{(host or ollama_host()).rstrip('/')}/api/tags"
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, ValueError):
        return []
    models = [str(m.get("name", "")) for m in data.get("models", []) if m.get("name")]
    return [m for m in models if "embed" not in m.lower()]


def pick_default_model(models: list[str], effort: str = "medium") -> str:
    if not models:
        return ""
    if effort == "high":
        for m in models:
            if any(tag in m.lower() for tag in ("9b", "14b", "32b", "70b")):
                return m
    for m in models:
        if "qwen" in m.lower() or "coder" in m.lower():
            return m
    return models[0]


def _ollama_tools(registry: ToolRegistry) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": spec["name"],
                "description": f"Permissions: {','.join(spec['permissions'])}. Use hashline=true on read_file before hashline_edit.",
                "parameters": spec["schema"],
            },
        }
        for spec in registry.describe()
    ]


def _post_chat(
    host: str,
    model: str,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None,
    timeout_s: float,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.1},
    }
    if tools:
        payload["tools"] = tools
    req = urllib.request.Request(
        f"{host.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _parse_fallback_tool_calls(content: str) -> list[dict[str, Any]]:
    """Parse {"name": ..., "arguments": {...}} if a small model emits JSON in content."""
    txt = content.strip()
    if not (txt.startswith("{") and txt.endswith("}")):
        return []
    try:
        obj = json.loads(txt)
    except ValueError:
        return []
    if (
        isinstance(obj, dict)
        and isinstance(obj.get("name"), str)
        and isinstance(obj.get("arguments"), dict)
    ):
        return [{"function": {"name": obj["name"], "arguments": obj["arguments"]}}]
    return []


def run_ollama_agent(
    repo_root: Path,
    wt_dir: Path,
    prompt: str,
    *,
    model: str = "",
    effort: str = "medium",
    timeout_s: int = 180,
    max_turns: int = 8,
    protected_tests: list[str] | None = None,
    allow_writes: bool = True,
    chat_fn: Any = None,
) -> dict[str, Any]:
    """Execute a bounded tool-calling loop against local Ollama and return normalized result + usage."""
    host = ollama_host()
    chosen_model = model or pick_default_model(list_models(host), effort=effort)
    if not chosen_model:
        return {
            "ok": False,
            "model": "ollama",
            "stdout": "",
            "stderr": "OLLAMA_UNAVAILABLE: no non-embedding models found or daemon unreachable",
            "returncode": 1,
            "elapsed_s": 0.0,
            "usage": None,
        }

    pol = load_policy(repo_root)
    auto = pol.get("autonomy", {})
    cb = pol.get("circuit_breaker", {})
    deny_globs = tuple(auto.get("hard_deny_paths", (".env", ".env.*", ".workrig/**")))
    deny_cmds = tuple(
        auto.get(
            "hard_deny_cmds",
            ("--no-verify", "git push --force", "git reset --hard", "rm -rf /"),
        )
    )
    perms = {"read", "write"} if allow_writes else {"read"}
    registry = default_registry(
        wt_dir,
        perms,
        protected_tests=protected_tests,
        deny_globs=deny_globs,
        deny_cmds=deny_cmds,
    )
    tools = _ollama_tools(registry) if allow_writes else None

    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "You are a precise coding agent. Use the provided tools to inspect files, "
                "apply minimal edits (prefer read_file with hashline=true then hashline_edit), "
                "and run verification tests before giving your final concise summary."
            ),
        },
        {"role": "user", "content": prompt},
    ]

    t0 = time.time()
    prompt_tokens = 0
    completion_tokens = 0
    call_counts: dict[str, int] = {}
    consecutive_denials = 0
    nudge_at = int(cb.get("identical_call_nudge", 3))
    stop_at = int(cb.get("identical_call_stop", 6))
    halt_denials = int(cb.get("consecutive_denials_halt", 3))
    turns = max(1, max_turns or 8)
    last_text = ""

    for _ in range(turns):
        remaining = max(5.0, float(timeout_s) - (time.time() - t0))
        if remaining <= 5.0 and last_text:
            break
        try:
            resp = (chat_fn or _post_chat)(
                host, chosen_model, messages, tools, remaining
            )
        except (OSError, urllib.error.URLError, TimeoutError, ValueError) as exc:
            return {
                "ok": False,
                "model": chosen_model,
                "stdout": last_text,
                "stderr": f"OLLAMA_ERROR: {exc}",
                "returncode": 1,
                "elapsed_s": round(time.time() - t0, 3),
                "usage": {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": prompt_tokens + completion_tokens,
                }
                if (prompt_tokens + completion_tokens) > 0
                else None,
            }

        prompt_tokens += int(resp.get("prompt_eval_count") or 0)
        completion_tokens += int(resp.get("eval_count") or 0)
        msg = resp.get("message") or {}
        content = str(msg.get("content") or "")
        if content:
            last_text = content
        tool_calls = msg.get("tool_calls") or _parse_fallback_tool_calls(content)
        messages.append(
            {
                "role": "assistant",
                "content": content,
                **({"tool_calls": tool_calls} if tool_calls else {}),
            }
        )

        if not tool_calls:
            return {
                "ok": True,
                "model": chosen_model,
                "stdout": last_text,
                "stderr": "",
                "returncode": 0,
                "elapsed_s": round(time.time() - t0, 3),
                "usage": {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": prompt_tokens + completion_tokens,
                },
            }

        for tc in tool_calls:
            fn = tc.get("function") or {}
            name = str(fn.get("name") or "")
            args = fn.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except ValueError:
                    args = {}
            sig = f"{name}:{json.dumps(args, sort_keys=True)}"
            call_counts[sig] = call_counts.get(sig, 0) + 1
            if call_counts[sig] >= stop_at:
                return {
                    "ok": False,
                    "model": chosen_model,
                    "stdout": last_text,
                    "stderr": f"CIRCUIT_BREAKER: repeated identical tool call {name}",
                    "returncode": 2,
                    "elapsed_s": round(time.time() - t0, 3),
                    "usage": {
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": prompt_tokens + completion_tokens,
                    },
                }

            res = registry.call(name, args)
            if not res.get("ok"):
                consecutive_denials += 1
                if consecutive_denials >= halt_denials:
                    return {
                        "ok": False,
                        "model": chosen_model,
                        "stdout": last_text,
                        "stderr": f"CIRCUIT_BREAKER: {consecutive_denials} consecutive tool denials ({res.get('error')})",
                        "returncode": 2,
                        "elapsed_s": round(time.time() - t0, 3),
                        "usage": {
                            "prompt_tokens": prompt_tokens,
                            "completion_tokens": completion_tokens,
                            "total_tokens": prompt_tokens + completion_tokens,
                        },
                    }
            else:
                consecutive_denials = 0

            tool_out = json.dumps(res)[:6000]
            if call_counts[sig] >= nudge_at:
                tool_out += "\n[workrig] Notice: identical tool call repeated; change approach or finish."
            messages.append({"role": "tool", "content": tool_out})

    return {
        "ok": bool(last_text),
        "model": chosen_model,
        "stdout": last_text,
        "stderr": "MAX_TURNS_REACHED" if not last_text else "",
        "returncode": 0 if last_text else 1,
        "elapsed_s": round(time.time() - t0, 3),
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        },
    }
