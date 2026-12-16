#!/usr/bin/env python3
"""Jarvis-Lite v2 — Production Ollama/MLX Intern Engine (stdlib only)."""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

DEFAULT_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
PREFERRED_PREFIXES = (
    "qwen3.5:9b",
    "qwen3.5:4b",
    "gemma4:e4b",
    "qwen2.5-coder:7b",
    "qwen2.5-coder:3b",
    "qwen2.5-coder",
    "llama3.2",
)
BREAKER_PATH = os.path.expanduser("~/.config/avengers/jarvis-breaker.json")
TELEMETRY_PATH = os.path.expanduser("~/.config/avengers/jarvis-telemetry.jsonl")


def _load_breaker() -> dict:
    if os.path.exists(BREAKER_PATH):
        try:
            with open(BREAKER_PATH, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            return {"failures": 0, "open_until": 0.0}
    return {"failures": 0, "open_until": 0.0}


def _save_breaker(state: dict) -> None:
    os.makedirs(os.path.dirname(BREAKER_PATH), mode=0o700, exist_ok=True)
    with open(BREAKER_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f)


def _log_telemetry(record: dict) -> None:
    os.makedirs(os.path.dirname(TELEMETRY_PATH), mode=0o700, exist_ok=True)
    with open(TELEMETRY_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def http_json(url: str, payload: dict | None = None, timeout: int = 10) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(
        url, data=data, headers=headers, method="POST" if data else "GET"
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def pick_model(requested: str | None) -> tuple[str | None, list[str]]:
    tags = http_json(f"{DEFAULT_HOST}/api/tags", timeout=3)
    models = [
        m["name"] for m in tags.get("models", []) if isinstance(m, dict) and "name" in m
    ]
    if not models:
        return None, []
    if requested:
        return requested, models
    for prefix in PREFERRED_PREFIXES:
        for m in models:
            if m.startswith(prefix):
                return m, models
    return models[0], models


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run a low-tier task on Jarvis-Lite (Ollama/MLX)."
    )
    parser.add_argument("prompt", nargs="?", help="Prompt text (or pass via stdin)")
    parser.add_argument("--model", default=None, help="Explicit Ollama model name")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Only check Ollama availability and list models",
    )
    parser.add_argument(
        "--json-only", action="store_true", help="Require valid JSON output"
    )
    args = parser.parse_args()

    os.environ.setdefault("OLLAMA_FLASH_ATTENTION", "1")
    os.environ.setdefault("OLLAMA_KV_CACHE_TYPE", "q8_0")

    breaker = _load_breaker()
    if not args.check and time.time() < breaker.get("open_until", 0.0):
        print(
            "Jarvis-Lite: circuit breaker open (3 strikes); escalating to cloud.",
            file=sys.stderr,
        )
        return 2

    try:
        model, models = pick_model(args.model)
    except (urllib.error.URLError, TimeoutError, OSError):
        print(
            f"Jarvis-Lite: unavailable (Ollama not reachable at {DEFAULT_HOST}; "
            "run 'OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 ollama serve' + 'ollama pull qwen3.5:4b' to enable local offload).",
            file=sys.stderr,
        )
        return 2

    if args.check:
        if models:
            print(
                f"Jarvis-Lite: ready (host={DEFAULT_HOST}, models={', '.join(models)})"
            )
            return 0
        print(
            f"Jarvis-Lite: Ollama running at {DEFAULT_HOST}, but 0 models pulled. Run: ollama pull qwen3.5:4b"
        )
        return 1

    if not model:
        print(
            "Jarvis-Lite: no local models pulled. Fallback to cloud.", file=sys.stderr
        )
        return 2

    prompt = args.prompt
    if not prompt and not sys.stdin.isatty():
        prompt = sys.stdin.read().strip()
    if not prompt:
        parser.error("Provide a prompt argument or stdin.")

    if len(prompt) > 48000:
        print(
            "Jarvis-Lite: context_gt_12k escalation triggered; route to cloud.",
            file=sys.stderr,
        )
        return 2

    t0 = time.time()
    try:
        res = http_json(
            f"{DEFAULT_HOST}/api/chat",
            payload={
                "model": model,
                "think": False,
                "stream": False,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are Jarvis-Lite, a fast local engineering intern. Be concise, factual, and never invent file paths or outputs.",
                    },
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=120,
        )
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        failures = breaker.get("failures", 0) + 1
        _save_breaker(
            {
                "failures": failures,
                "open_until": time.time() + 60 if failures >= 3 else 0.0,
            }
        )
        print(
            f"Jarvis-Lite: request failed ({exc}); escalating to cloud.",
            file=sys.stderr,
        )
        return 2

    _save_breaker({"failures": 0, "open_until": 0.0})
    text = res.get("message", {}).get("content", "").strip()
    if args.json_only:
        try:
            json.loads(text)
        except json.JSONDecodeError:
            print(
                "Jarvis-Lite: schema_fail escalation triggered; invalid JSON.",
                file=sys.stderr,
            )
            return 2

    eval_count = res.get("eval_count", 0)
    eval_ns = max(1, res.get("eval_duration", 1))
    tok_s = round(eval_count / (eval_ns / 1e9), 1)
    _log_telemetry(
        {
            "ts": time.time(),
            "model": model,
            "prompt_eval_cached_count": res.get("prompt_eval_count", 0),
            "eval_count": eval_count,
            "tok_per_sec": tok_s,
            "est_usd_saved": round((eval_count / 1000.0) * 0.003, 6),
            "elapsed_s": round(time.time() - t0, 2),
        }
    )
    print(f"[Jarvis-Lite | model={model} | {tok_s} tok/s]")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
