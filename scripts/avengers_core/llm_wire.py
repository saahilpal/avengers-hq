"""Zero-dependency stdlib LLM adapters (OpenAI Chat Completions + Anthropic Messages) & wiring."""

import json
import os
import platform
import subprocess
import urllib.error
import urllib.request

from .contracts import ToolResult

PROVIDER_DEFAULTS = {
    "ollama": ("openai", "http://127.0.0.1:11434/v1", "qwen2.5-coder:3b", None),
    "lmstudio": ("openai", "http://127.0.0.1:1234/v1", "local-model", None),
    "vllm": ("openai", "http://127.0.0.1:8000/v1", "default", None),
    "openai": ("openai", "https://api.openai.com/v1", "gpt-4o-mini", "OPENAI_API_KEY"),
    "openrouter": (
        "openai",
        "https://openrouter.ai/api/v1",
        "openai/gpt-4o-mini",
        "OPENROUTER_API_KEY",
    ),
    "gemini": (
        "openai",
        "https://generativelanguage.googleapis.com/v1beta/openai",
        "gemini-2.5-flash",
        "GEMINI_API_KEY",
    ),
    "anthropic": (
        "anthropic",
        "https://api.anthropic.com/v1",
        "claude-3-5-haiku-latest",
        "ANTHROPIC_API_KEY",
    ),
}


def _read_secrets_file() -> dict[str, str]:
    path = os.path.expanduser("~/.config/avengers/secrets.env")
    if not os.path.exists(path):
        return {}
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def probe_secret(env_name: str | None) -> str | None:
    if not env_name:
        return None
    if os.environ.get(env_name):
        return os.environ[env_name]
    sys_name = platform.system()
    if sys_name == "Darwin":
        r = subprocess.run(
            ["security", "find-generic-password", "-s", f"avengers-{env_name}", "-w"],
            check=False,
            text=True,
            capture_output=True,
        )
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    elif sys_name == "Linux":
        r = subprocess.run(
            ["secret-tool", "lookup", "service", "avengers", "key", env_name],
            check=False,
            text=True,
            capture_output=True,
        )
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    return _read_secrets_file().get(env_name)


def chat_completion(
    adapter_kind: str,
    base_url: str,
    model: str,
    api_key: str | None,
    prompt: str,
    max_tokens: int = 32,
    timeout: int = 10,
) -> ToolResult:
    headers = {"Content-Type": "application/json"}
    if adapter_kind == "anthropic":
        url = f"{base_url.rstrip('/')}/messages"
        if api_key:
            headers["x-api-key"] = api_key
        headers["anthropic-version"] = "2023-06-01"
        payload = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
    else:
        url = f"{base_url.rstrip('/')}/chat/completions"
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        payload = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if "11434" in base_url:
            payload["reasoning_effort"] = "none"

    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        if adapter_kind == "anthropic":
            content = "".join(
                b.get("text", "")
                for b in body.get("content", [])
                if isinstance(b, dict)
            )
        else:
            content = body["choices"][0]["message"]["content"]
        return ToolResult(ok=True, data={"model": model, "text": content})
    except urllib.error.HTTPError as exc:
        code = exc.code
        msg = str(exc)
        exc.close()
        return ToolResult(
            ok=False,
            error_code=f"HTTP_{code}",
            retryable=code >= 500,
            data=msg,
        )
    except (urllib.error.URLError, TimeoutError, OSError, KeyError, IndexError) as exc:
        return ToolResult(
            ok=False, error_code="CONNECTION_FAILED", retryable=True, data=str(exc)
        )


def _pick_ollama_model(default_model: str) -> str:
    try:
        with urllib.request.urlopen(
            "http://127.0.0.1:11434/api/tags", timeout=2
        ) as resp:
            tags = json.loads(resp.read().decode("utf-8"))
        models = [
            m["name"]
            for m in tags.get("models", [])
            if isinstance(m, dict) and "name" in m
        ]
        for pref in ("qwen3.5", "qwen2.5-coder", "qwen2.5", "gemma4"):
            for m in models:
                if m.startswith(pref):
                    return m
        if models:
            return models[0]
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return default_model
    return default_model


def wire_provider(provider: str = "auto", smoke_test: bool = True) -> ToolResult:
    candidates = list(PROVIDER_DEFAULTS.keys()) if provider == "auto" else [provider]
    for name in candidates:
        if name not in PROVIDER_DEFAULTS:
            return ToolResult(
                ok=False,
                error_code="UNKNOWN_PROVIDER",
                data=f"Unknown provider: {name}",
            )
        kind, base_url, model, env_key = PROVIDER_DEFAULTS[name]
        if name == "ollama":
            model = _pick_ollama_model(model)
        key = probe_secret(env_key)
        if env_key and not key:
            continue
        if smoke_test:
            res = chat_completion(
                kind,
                base_url,
                model,
                key,
                "Reply OK.",
                max_tokens=4,
                timeout=3 if provider == "auto" else 20,
            )
            if not res.ok:
                if provider == "auto":
                    continue
                return res
        cfg_dir = os.path.expanduser("~/.config/avengers")
        os.makedirs(cfg_dir, mode=0o700, exist_ok=True)
        cfg_path = os.path.join(cfg_dir, "wire.json")
        with open(cfg_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "provider": name,
                    "adapter": kind,
                    "base_url": base_url,
                    "model": model,
                },
                f,
                indent=2,
            )
        os.chmod(cfg_path, 0o600)
        return ToolResult(
            ok=True,
            data={
                "provider": name,
                "adapter": kind,
                "base_url": base_url,
                "model": model,
                "config": cfg_path,
            },
        )
    return ToolResult(
        ok=False,
        error_code="NO_PROVIDER_REACHABLE",
        retryable=True,
        data="No LLM provider reachable or configured.",
    )
