"""CLI subprocess runner (agy/codex/claude), model detection, cold-restart cascade, and R=1 review."""

from __future__ import annotations

import re
import shutil
import subprocess
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .blackboard import (
    append_event,
    get_run_briefing,
    record_scorecard,
    update_run,
    update_subtask_pgid,
)
from .policy_hook import build_clean_env, load_policy, wrap_untrusted
from .worktree import kill_process_group

DEFAULT_ROUTES_PATH = (
    Path(__file__).resolve().parent.parent / "config" / "model_routes.toml"
)


@dataclass
class RunAttempt:
    ok: bool
    tier: str
    cli: str
    model: str
    stdout: str
    stderr: str
    returncode: int
    elapsed_s: float
    timed_out: bool = False
    usage: dict[str, int] | None = None


def load_routes(repo_root: Path | None = None) -> dict[str, Any]:
    p = (
        repo_root / "config" / "model_routes.toml"
        if repo_root and (repo_root / "config" / "model_routes.toml").is_file()
        else DEFAULT_ROUTES_PATH
    )
    with p.open("rb") as f:
        return tomllib.load(f)


def resolve_available_cli(preferred: str) -> str | None:
    if preferred != "auto" and shutil.which(preferred):
        return preferred
    for cand in ("agy", "codex", "claude"):
        if shutil.which(cand):
            return cand
    return None


def detect_cli_model(cli: str, configured: str = "", effort: str = "medium") -> str:
    """Detect a valid installed model for the CLI instead of hardcoding stale names."""
    if configured:
        return configured
    if cli == "agy" and shutil.which("agy"):
        try:
            p = subprocess.run(["agy", "models"], check=False, text=True, capture_output=True, timeout=10)
        except subprocess.TimeoutExpired:
            return ""
        models = [
            ln.split("\t", 1)[0].strip() for ln in p.stdout.splitlines() if "\t" in ln
        ]
        for m in models:
            if effort in m:
                return m
        return models[0] if models else ""
    if cli == "codex":
        cfg = Path.home() / ".codex" / "config.toml"
        if cfg.is_file():
            try:
                data = tomllib.loads(cfg.read_text(encoding="utf-8"))
                return str(data.get("model", ""))
            except (OSError, tomllib.TOMLDecodeError):
                return ""
    return ""


def parse_usage(stdout: str, stderr: str) -> dict[str, int] | None:
    text = f"{stdout}\n{stderr}"
    match = re.search(r"(?:tokens used|total tokens)\s*[:\n ]+([0-9][0-9,]*)", text, re.IGNORECASE)
    return {"total_tokens": int(match.group(1).replace(",", ""))} if match else None


def write_claude_hook_settings(wt_dir: Path) -> Path:
    """Create a temporary Claude Code settings file registering workrig PreToolUse hook."""
    import json
    import sys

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
        cmd = [
            "agy",
            "--output-format",
            "text",
            "--effort",
            effort,
            "--mode",
            "accept-edits",
            "--no-server",
        ]
        if sandbox == "seatbelt" and not internet_access:
            cmd.extend(["--sandbox", "--dangerously-skip-permissions"])
        if model:
            cmd.extend(["--model", model])
        cmd.extend(["-p", prompt])
        return cmd
    if cli == "codex":
        sb = (
            "danger-full-access"
            if (sandbox != "seatbelt" or internet_access)
            else "workspace-write"
        )
        cmd = ["codex", "exec", "-s", sb, "-c", f'model_reasoning_effort="{effort}"']
        if model:
            cmd.extend(["-m", model])
        cmd.append(prompt)
        return cmd
    if cli == "claude":
        cmd = ["claude", "-p", "--permission-mode", "acceptEdits"]
        if settings_path:
            cmd.extend(["--settings", str(settings_path)])
        if max_turns > 0:
            cmd.extend(["--max-turns", str(max_turns)])
        if model:
            cmd.extend(["--model", model])
        cmd.append(prompt)
        return cmd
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
    if unattended and shutil.which("caffeinate"):
        cmd = ["caffeinate", "-i", *cmd]
    return cmd


def invoke_cli_subprocess(
    repo_root: Path,
    wt_dir: Path,
    run_id: str,
    cli: str,
    prompt: str,
    model: str = "",
    effort: str = "medium",
    timeout_s: int = 180,
    sandbox: str = "seatbelt",
    unattended: bool = False,
    subtask_id: str = "st-01",
    max_turns: int = 0,
    cmd_override: list[str] | None = None,
    internet_access: bool = False,
) -> RunAttempt:
    pol = load_policy(repo_root)
    env = build_clean_env(pol)
    env["WORKRIG_WORKTREE"] = str(wt_dir)
    env["WORKRIG_RUN_ID"] = run_id
    env["WORKRIG_INTERNET_ACCESS"] = "1" if internet_access else "0"
    settings_path = write_claude_hook_settings(wt_dir) if cli == "claude" else None
    cmd = cmd_override or build_cli_command(
        cli,
        prompt,
        model=model,
        effort=effort,
        sandbox=sandbox,
        settings_path=settings_path,
        max_turns=max_turns,
        internet_access=internet_access,
    )
    cmd = wrap_sandbox_and_unattended(
        cmd, sandbox=sandbox, unattended=unattended, wt_dir=wt_dir
    )
    t0 = time.time()
    proc = subprocess.Popen(
        cmd,
        cwd=str(wt_dir),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    update_run(repo_root, run_id, pgid=proc.pid)
    update_subtask_pgid(repo_root, run_id, subtask_id, proc.pid)
    try:
        out, err = proc.communicate(timeout=timeout_s)
        elapsed = round(time.time() - t0, 3)
        return RunAttempt(
            ok=proc.returncode == 0,
            tier="",
            cli=cli,
            model=model or "default",
            stdout=out,
            stderr=err,
            returncode=proc.returncode,
            elapsed_s=elapsed,
            usage=parse_usage(out, err),
        )
    except subprocess.TimeoutExpired:
        kill_process_group(proc.pid)
        if proc.poll() is None:
            proc.kill()
        try:
            out, err = proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, err = proc.communicate()
        return RunAttempt(
            ok=False,
            tier="",
            cli=cli,
            model=model or "default",
            stdout=out or "",
            stderr=(err or "") + f"\nTIMEOUT after {timeout_s}s",
            returncode=124,
            elapsed_s=round(time.time() - t0, 3),
            timed_out=True,
            usage=parse_usage(out or "", err or ""),
        )


def run_cascade(
    repo_root: Path,
    wt_dir: Path,
    run_id: str,
    task_type: str,
    prompt_builder: Any,
    cli_override: str = "auto",
    mode_override: str = "auto",
    sandbox: str = "seatbelt",
    unattended: bool = False,
    subtask_id: str = "st-01",
    runner_override: Any = None,
    internet_access: bool = False,
    preferred_tier: str | None = None,
) -> list[RunAttempt]:
    """Cold-restart cascade: fast tier first; on timeout/failure, cold-restart on frontier."""
    routes = load_routes(repo_root)
    defaults = routes.get("defaults", {})
    order = list(defaults.get("cascade_order", ["fast", "frontier"]))
    if preferred_tier and preferred_tier in order:
        order = [preferred_tier, *[t for t in order if t != preferred_tier]]
    hard_usd_cap = float(defaults.get("hard_usd_cap", 2.00))
    tiers = routes.get("tiers", {})
    attempts: list[RunAttempt] = []
    rejected: list[str] = []
    timeout_count = 0
    fallback_cli: str | None = None
    switched = False

    for tier in order:
        brief = get_run_briefing(repo_root, run_id)
        cur_spend = float(brief["run"].get("spend_usd", 0.0)) if brief else 0.0
        if cur_spend >= hard_usd_cap:
            attempts.append(
                RunAttempt(
                    ok=False,
                    tier=tier,
                    cli="cap",
                    model="cap",
                    stdout="",
                    stderr=f"HARD_USD_CAP_REACHED: {cur_spend:.4f} >= {hard_usd_cap:.4f}",
                    returncode=125,
                    elapsed_s=0.0,
                )
            )
            break
        tcfg = tiers.get("frontier" if tier == "fallback" else tier, {})
        preferred_cli = fallback_cli if tier == "fallback" else (cli_override if cli_override != "auto" else tcfg.get("cli", "auto"))
        cli = resolve_available_cli(preferred_cli) or (str(tcfg.get("cli", "agy")) if runner_override else None)
        if not cli:
            continue
        effort = str(tcfg.get("effort", "medium"))
        model = detect_cli_model(cli, str(tcfg.get("model", "")), effort=effort)
        if cli == "agy" and model.endswith("-low"):
            effort = "low"
        mode = (
            tcfg.get("harness_mode", "heavy")
            if mode_override == "auto"
            else mode_override
        )
        timeout_s = int(tcfg.get("timeout_s", 180))
        max_turns = int(tcfg.get("max_turns", 0))
        prompt = prompt_builder(mode=mode, rejected=rejected)

        if runner_override:
            att = runner_override(
                tier=tier, cli=cli, model=model, prompt=prompt, timeout_s=timeout_s
            )
        else:
            att = invoke_cli_subprocess(
                repo_root,
                wt_dir,
                run_id,
                cli=cli,
                prompt=prompt,
                model=model,
                effort=effort,
                timeout_s=timeout_s,
                sandbox=sandbox,
                unattended=unattended,
                subtask_id=subtask_id,
                max_turns=max_turns,
                internet_access=internet_access,
            )
        att.tier = tier
        attempts.append(att)
        tokens = max(1, (len(prompt) + len(att.stdout)) // 4)
        measurement_source = "provider" if att.usage else "heuristic"
        if att.usage:
            tokens = int(att.usage.get("total_tokens", tokens))
        rate = float(tcfg.get("usd_per_1k_tokens", 0.005))
        usd = round((tokens / 1000.0) * rate, 6)
        brief = get_run_briefing(repo_root, run_id)
        prev_spend = float(brief["run"].get("spend_usd", 0.0)) if brief else 0.0
        update_run(repo_root, run_id, spend_usd=round(prev_spend + usd, 6))
        record_scorecard(
            repo_root,
            run_id,
            task_type,
            att.model,
            att.ok,
            tokens=tokens,
            usd=usd,
            elapsed_s=att.elapsed_s,
        )
        append_event(
            repo_root,
            run_id,
            "model_attempt",
            "passed" if att.ok else "failed",
            {
                "attempt": len(attempts),
                "tier": tier,
                "cli": cli,
                "model": att.model,
                "tokens": tokens,
                "measurement_source": measurement_source,
                "usd_estimate": usd,
                "elapsed_s": att.elapsed_s,
                "returncode": att.returncode,
                "timed_out": att.timed_out,
            },
            subtask_id=subtask_id,
        )
        if att.ok:
            break
        if att.timed_out:
            timeout_count += 1
        if timeout_count >= 2 and not switched:
            candidates = [candidate for candidate in ("claude", "codex", "agy") if candidate != cli and shutil.which(candidate)]
            if candidates:
                fallback_cli = candidates[0]
                switched = True
                order.append("fallback")
                append_event(repo_root, run_id, "provider_switch", "fallback", {"from": cli, "to": fallback_cli, "reason": "two timeouts"}, subtask_id=subtask_id)
        err_snip = (att.stderr or att.stdout or "").strip()[:160].replace("\n", " ")
        rejected.append(
            f"{tier}/{cli}: exit={att.returncode} timeout={att.timed_out} {err_snip}"
        )
    return attempts


def run_cross_model_review(
    repo_root: Path,
    wt_dir: Path,
    run_id: str,
    goal: str,
    diff_text: str,
    builder_cli: str,
    sandbox: str = "seatbelt",
    runner_override: Any = None,
) -> dict[str, Any]:
    """R=1 clean-context, diff-only cross-model reviewer (max 1 round, fail-closed)."""
    rcfg = load_routes(repo_root).get("review", {})
    if not rcfg.get("enabled", True):
        return {
            "reviewed": False,
            "approved": True,
            "notes": "review disabled in config",
        }
    effort = str(rcfg.get("effort", "high"))
    alt_cli = (
        "codex"
        if builder_cli != "codex" and shutil.which("codex")
        else (
            "agy"
            if builder_cli != "agy" and shutil.which("agy")
            else resolve_available_cli("auto")
        )
    ) or (
        "codex"
        if runner_override and builder_cli != "codex"
        else ("agy" if runner_override else None)
    )
    if not alt_cli or (not runner_override and alt_cli == builder_cli):
        return {
            "reviewed": False,
            "approved": True,
            "notes": "no distinct cross-model reviewer CLI available",
        }
    wrapped_diff = wrap_untrusted("git_diff", diff_text[:6000])
    review_prompt = (
        "You are an independent diff-only code reviewer. Approve or flag concrete bugs only.\n"
        f"Goal: {goal}\n\n{wrapped_diff}\n\n"
        "Reply starting with APPROVE or REJECT followed by 1-3 concise bullets."
    )
    if runner_override:
        att = runner_override(
            tier="review",
            cli=alt_cli,
            model="review",
            prompt=review_prompt,
            timeout_s=120,
        )
    else:
        att = invoke_cli_subprocess(
            repo_root,
            wt_dir,
            run_id,
            cli=alt_cli,
            prompt=review_prompt,
            effort=effort,
            timeout_s=120,
            sandbox=sandbox,
        )
    txt = att.stdout.strip()
    approved = att.ok and txt.upper().startswith("APPROVE")
    return {"reviewed": True, "cli": alt_cli, "approved": approved, "notes": txt[:500]}
