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
    return [
        str(m["name"])
        for m in data.get("models", [])
        if m.get("name") and "embed" not in str(m["name"]).lower()
    ]


def pick_default_model(models: list[str], effort: str = "medium") -> str:
    if not models:
        return ""
    for m in models:
        if any(tag in m.lower() for tag in ("9b", "14b", "32b", "70b")):
            return m
    return next(
        (m for m in models if "qwen" in m.lower() or "coder" in m.lower()), models[0]
    )


def _ollama_tools(registry: ToolRegistry) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": s["name"],
                "description": f"Permissions: {','.join(s['permissions'])}. Use hashline=true on read_file before hashline_edit.",
                "parameters": s["schema"],
            },
        }
        for s in registry.describe()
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


def _usage_dict(prompt_tokens: int, completion_tokens: int) -> dict[str, int]:
    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
    }


def _build_registry(
    repo_root: Path, wt_dir: Path, protected_tests: list[str] | None, allow_writes: bool
) -> tuple[ToolRegistry, dict[str, Any]]:
    pol = load_policy(repo_root)
    auto = pol.get("autonomy", {})
    deny_globs = tuple(auto.get("hard_deny_paths", (".env", ".env.*", ".workrig/**")))
    deny_cmds = tuple(
        auto.get(
            "hard_deny_cmds",
            ("--no-verify", "git push --force", "git reset --hard", "rm -rf /"),
        )
    )
    reg = default_registry(
        wt_dir,
        {"read", "write"} if allow_writes else {"read"},
        protected_tests=protected_tests,
        deny_globs=deny_globs,
        deny_cmds=deny_cmds,
    )
    return reg, pol.get("circuit_breaker", {})


def _run_tool_batch(
    registry: ToolRegistry,
    tool_calls: list[dict[str, Any]],
    messages: list[dict[str, Any]],
    call_counts: dict[str, int],
    consecutive_denials: int,
    cb: dict[str, Any],
) -> tuple[int, str]:
    nudge_at, stop_at, halt_at = (
        int(cb.get("identical_call_nudge", 3)),
        int(cb.get("identical_call_stop", 6)),
        int(cb.get("consecutive_denials_halt", 3)),
    )
    for tc in tool_calls:
        fn = tc.get("function") or {}
        name, args = str(fn.get("name") or ""), fn.get("arguments") or {}
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                args = {}
        sig = f"{name}:{json.dumps(args, sort_keys=True)}"
        call_counts[sig] = call_counts.get(sig, 0) + 1
        if call_counts[sig] >= stop_at:
            return (
                consecutive_denials,
                f"CIRCUIT_BREAKER: repeated identical tool call {name}",
            )
        res = registry.call(name, args)
        consecutive_denials = 0 if res.get("ok") else consecutive_denials + 1
        if consecutive_denials >= halt_at:
            return (
                consecutive_denials,
                f"CIRCUIT_BREAKER: {consecutive_denials} consecutive tool denials ({res.get('error')})",
            )
        out = json.dumps(res)[:6000]
        if call_counts[sig] >= nudge_at:
            out += "\n[workrig] Notice: identical tool call repeated; change approach or finish."
        messages.append({"role": "tool", "content": out})
    return consecutive_denials, ""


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
    chosen = model or pick_default_model(list_models(host), effort=effort)
    if not chosen:
        return {
            "ok": False,
            "model": "ollama",
            "stdout": "",
            "stderr": "OLLAMA_UNAVAILABLE",
            "returncode": 1,
            "elapsed_s": 0.0,
            "usage": None,
        }
    registry, cb = _build_registry(repo_root, wt_dir, protected_tests, allow_writes)
    tools = _ollama_tools(registry) if allow_writes else None
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": "You are a precise coding agent. Use the provided tools to inspect files, apply minimal edits (prefer read_file with hashline=true then hashline_edit), and run tests before summarizing.",
        },
        {"role": "user", "content": prompt},
    ]
    t0, pt, ct, denials, last_text, nudged_write = time.time(), 0, 0, 0, "", False
    call_counts: dict[str, int] = {}
    for _ in range(max(1, max_turns or 8)):
        rem = max(5.0, float(timeout_s) - (time.time() - t0))
        if rem <= 5.0 and last_text:
            break
        try:
            resp = (chat_fn or _post_chat)(host, chosen, messages, tools, rem)
        except (OSError, urllib.error.URLError, TimeoutError, ValueError) as exc:
            return {
                "ok": False,
                "model": chosen,
                "stdout": last_text,
                "stderr": f"OLLAMA_ERROR: {exc}",
                "returncode": 1,
                "elapsed_s": round(time.time() - t0, 3),
                "usage": _usage_dict(pt, ct) if (pt + ct) else None,
            }
        pt, ct = (
            pt + int(resp.get("prompt_eval_count") or 0),
            ct + int(resp.get("eval_count") or 0),
        )
        msg = resp.get("message") or {}
        content = str(msg.get("content") or "")
        last_text = content or last_text
        tcs = msg.get("tool_calls") or _parse_fallback_tool_calls(content)
        messages.append(
            {
                "role": "assistant",
                "content": content,
                **({"tool_calls": tcs} if tcs else {}),
            }
        )
        if not tcs:
            did_write = any(
                k.startswith(("write_file:", "hashline_edit:")) for k in call_counts
            )
            if allow_writes and not did_write and not nudged_write:
                nudged_write = True
                messages.append(
                    {
                        "role": "user",
                        "content": "You have not modified any files yet. Call read_file(hashline=true) and write_file or hashline_edit now.",
                    }
                )
                continue
            return {
                "ok": True,
                "model": chosen,
                "stdout": last_text,
                "stderr": "",
                "returncode": 0,
                "elapsed_s": round(time.time() - t0, 3),
                "usage": _usage_dict(pt, ct),
            }
        denials, err = _run_tool_batch(
            registry, tcs, messages, call_counts, denials, cb
        )
        if err:
            return {
                "ok": False,
                "model": chosen,
                "stdout": last_text,
                "stderr": err,
                "returncode": 2,
                "elapsed_s": round(time.time() - t0, 3),
                "usage": _usage_dict(pt, ct),
            }
    return {
        "ok": bool(last_text),
        "model": chosen,
        "stdout": last_text,
        "stderr": "" if last_text else "MAX_TURNS_REACHED",
        "returncode": 0 if last_text else 1,
        "elapsed_s": round(time.time() - t0, 3),
        "usage": _usage_dict(pt, ct),
    }
