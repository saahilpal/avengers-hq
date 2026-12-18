"""CLI command builders, model detection, and sandbox wrappers."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from .ollama import list_models as list_ollama_models
from .ollama import pick_default_model as pick_ollama_model


def resolve_available_cli(preferred: str) -> str | None:
    if preferred == "ollama":
        return "ollama" if list_ollama_models() else None
    if preferred != "auto" and shutil.which(preferred):
        return preferred
    for cand in ("agy", "codex", "claude"):
        if shutil.which(cand):
            return cand
    return "ollama" if preferred == "auto" and list_ollama_models() else None


def detect_cli_model(cli: str, configured: str = "", effort: str = "medium") -> str:
    if configured:
        return configured
    if cli == "ollama":
        return pick_ollama_model(list_ollama_models(), effort=effort)
    if cli == "agy" and shutil.which("agy"):
        p = subprocess.run(
            ["agy", "models"], check=False, text=True, capture_output=True, timeout=10
        )
        models = [
            ln.split("\t", 1)[0].strip() for ln in p.stdout.splitlines() if "\t" in ln
        ]
        return next((m for m in models if effort in m), models[0] if models else "")
    if cli == "codex":
        cfg = Path.home() / ".codex" / "config.toml"
        if cfg.is_file():
            try:
                return str(
                    tomllib.loads(cfg.read_text(encoding="utf-8")).get("model", "")
                )
            except (OSError, tomllib.TOMLDecodeError):
                return ""
    return ""


def write_claude_hook_settings(wt_dir: Path) -> Path:
    sp = wt_dir / ".workrig-claude-settings.json"
    cfg = {
        "hooks": {
            "PreToolUse": [
                {
                    "matcher": "*",
                    "hooks": [
                        {
                            "type": "command",
                            "command": f"{sys.executable} -m workrig.policy_hook",
                        }
                    ],
                }
            ]
        }
    }
    sp.write_text(json.dumps(cfg), encoding="utf-8")
    return sp


def build_cli_command(
    cli: str,
    prompt: str,
    model: str = "",
    effort: str = "medium",
    sandbox: str = "seatbelt",
    settings_path: Path | None = None,
    max_turns: int = 0,
    internet_access: bool = False,
) -> list[str]:
    if cli == "agy":
        cmd = ["agy", "--output-format", "text", "--effort", effort, "--mode", "auto"]
        if sandbox == "seatbelt" and not internet_access:
            cmd.append("--sandbox")
        return [*cmd, *(["--model", model] if model else []), "-p", prompt]
    if cli == "codex":
        sb = (
            "danger-full-access"
            if (sandbox != "seatbelt" or internet_access)
            else "workspace-write"
        )
        cmd = ["codex", "exec", "-s", sb, "-c", f'model_reasoning_effort="{effort}"']
        return [*cmd, *(["-m", model] if model else []), prompt]
    if cli == "claude":
        cmd = ["claude", "-p", "--permission-mode", "acceptEdits"]
        if settings_path:
            cmd.extend(["--settings", str(settings_path)])
        if max_turns > 0:
            cmd.extend(["--max-turns", str(max_turns)])
        return [*cmd, *(["--model", model] if model else []), prompt]
    raise ValueError(f"Unsupported CLI: {cli}")


def wrap_sandbox_and_unattended(
    cmd: list[str],
    sandbox: str = "seatbelt",
    unattended: bool = False,
    wt_dir: Path | None = None,
) -> list[str]:
    if sandbox == "microvm":
        if shutil.which("sbx"):
            cmd = ["sbx", "--clone", "--", *cmd]
        elif shutil.which("container"):
            mount = ["-v", f"{wt_dir}:/workspace", "-w", "/workspace"] if wt_dir else []
            cmd = ["container", "run", "--rm", *mount, *cmd]
        else:
            raise RuntimeError(
                "MICROVM_UNAVAILABLE: install `sbx` or Apple `container` for --sandbox microvm"
            )
    return (
        ["caffeinate", "-i", *cmd]
        if (unattended and shutil.which("caffeinate"))
        else cmd
    )
