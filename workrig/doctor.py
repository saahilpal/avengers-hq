"""Bounded provider and repository health checks."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import time
from pathlib import Path
from typing import Any

from .reachability import check_reachability
from .runner import load_routes


def _kill_group(proc: subprocess.Popen[str]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.wait(timeout=2)


def probe_command(command: list[str], timeout_s: float = 20.0) -> dict[str, Any]:
    started = time.monotonic()
    if not shutil.which(command[0]):
        return {"status": "missing", "elapsed_s": 0.0, "command": command[0]}
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        stdout, stderr = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        _kill_group(proc)
        try:
            proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
        return {"status": "hung", "elapsed_s": round(time.monotonic() - started, 3), "command": command[0]}
    combined = f"{stdout}\n{stderr}".lower()
    if any(word in combined for word in ("unauthorized", "unauthenticated", "not logged in", "login required", "401")):
        status = "unauthenticated"
    else:
        status = "ok" if proc.returncode == 0 else "error"
    return {"status": status, "elapsed_s": round(time.monotonic() - started, 3), "command": command[0], "returncode": proc.returncode, "detail": (stderr or stdout)[-300:]}


def _ping_command(cli: str, model: str = "") -> list[str]:
    if cli == "agy":
        command = ["agy", "--no-server", "--output-format", "text", "--effort", "low", "--mode", "plan", "--sandbox"]
        if model:
            command.extend(["--model", model])
        return [*command, "-p", "Reply with 1"]
    if cli == "codex":
        command = ["codex", "exec", "-s", "workspace-write", "-c", 'model_reasoning_effort="low"']
        if model:
            command.extend(["-m", model])
        return [*command, "Reply with 1"]
    if cli == "claude":
        command = ["claude", "-p", "--permission-mode", "default"]
        if model:
            command.extend(["--model", model])
        return [*command, "Reply with 1"]
    return [cli, "--version"]


def doctor(root: Path, timeout_s: float = 20.0) -> dict[str, Any]:
    routes = load_routes(root)
    results: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    for tier in routes.get("defaults", {}).get("cascade_order", ["fast", "frontier"]):
        config = routes.get("tiers", {}).get(tier, {})
        cli = str(config.get("cli", ""))
        if not cli or cli in seen:
            continue
        seen.add(cli)
        results[cli] = probe_command(_ping_command(cli, str(config.get("model", ""))), timeout_s)
    return {"providers": results, "healthy": [cli for cli, result in results.items() if result["status"] == "ok"], "reachability": check_reachability(root)}

