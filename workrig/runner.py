"""CLI subprocess runner (agy/codex/claude/ollama) and cold-restart cascade."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .blackboard import (
    add_run_spend,
    append_event,
    get_run_briefing,
    record_scorecard,
    update_run,
    update_subtask_pgid,
)
from .cli_commands import (
    build_cli_command,
    detect_cli_model,
    resolve_available_cli,
    wrap_sandbox_and_unattended,
    write_claude_hook_settings,
)
from .ollama import run_ollama_agent
from .policy_hook import build_clean_env, load_policy
from .review import run_cross_model_review
from .worktree import kill_process_group

__all__ = [
    "DEFAULT_ROUTES_PATH",
    "RunAttempt",
    "build_cli_command",
    "detect_cli_model",
    "invoke_cli_subprocess",
    "load_routes",
    "resolve_available_cli",
    "run_cascade",
    "run_cross_model_review",
    "wrap_sandbox_and_unattended",
    "write_claude_hook_settings",
]

WORKRIG_HOME = Path(__file__).resolve().parent.parent
DEFAULT_ROUTES_PATH = WORKRIG_HOME / "config" / "model_routes.toml"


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


def parse_usage(stdout: str, stderr: str = "") -> dict[str, int] | None:
    """Extract normalized token usage from CLI output when reported."""
    m = re.search(r"tokens used\s*\n\s*([\d,]+)", f"{stdout}\n{stderr}", re.IGNORECASE)
    return {"total_tokens": int(m.group(1).replace(",", ""))} if m else None


def _run_ollama_in_wt(
    repo_root: Path,
    wt_dir: Path,
    prompt: str,
    model: str,
    effort: str,
    timeout_s: int,
    max_turns: int,
) -> RunAttempt:
    pf = wt_dir / ".workrig-protected-tests.json"
    prot = json.loads(pf.read_text(encoding="utf-8")) if pf.is_file() else []
    res = run_ollama_agent(
        repo_root,
        wt_dir,
        prompt,
        model=model,
        effort=effort,
        timeout_s=timeout_s,
        max_turns=max_turns or 8,
        protected_tests=prot,
    )
    return RunAttempt(
        bool(res["ok"]),
        "",
        "ollama",
        str(res["model"]),
        str(res["stdout"]),
        str(res["stderr"]),
        int(res["returncode"]),
        float(res["elapsed_s"]),
        usage=res.get("usage"),
    )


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
    if cli == "ollama" and not cmd_override:
        return _run_ollama_in_wt(
            repo_root, wt_dir, prompt, model, effort, timeout_s, max_turns
        )
    env = build_clean_env(load_policy(repo_root))
    env.update(
        {
            "WORKRIG_WORKTREE": str(wt_dir),
            "WORKRIG_RUN_ID": run_id,
            "WORKRIG_INTERNET_ACCESS": "1" if internet_access else "0",
        }
    )
    sp = write_claude_hook_settings(wt_dir) if cli == "claude" else None
    cmd = wrap_sandbox_and_unattended(
        cmd_override
        or build_cli_command(
            cli,
            prompt,
            model=model,
            effort=effort,
            sandbox=sandbox,
            settings_path=sp,
            max_turns=max_turns,
            internet_access=internet_access,
        ),
        sandbox=sandbox,
        unattended=unattended,
        wt_dir=wt_dir,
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
        return RunAttempt(
            proc.returncode == 0,
            "",
            cli,
            model or "default",
            out,
            err,
            proc.returncode,
            round(time.time() - t0, 3),
        )
    except subprocess.TimeoutExpired:
        kill_process_group(proc.pid)
        out, err = proc.communicate()
        return RunAttempt(
            False,
            "",
            cli,
            model or "default",
            out or "",
            (err or "") + f"\nTIMEOUT after {timeout_s}s",
            124,
            round(time.time() - t0, 3),
            timed_out=True,
        )


def _record_attempt(
    repo_root: Path,
    run_id: str,
    subtask_id: str,
    task_type: str,
    tier: str,
    cli: str,
    tcfg: dict[str, Any],
    prompt: str,
    att: RunAttempt,
    attempt_num: int,
) -> None:
    tokens = max(1, (len(prompt) + len(att.stdout)) // 4)
    src = "provider" if att.usage else "heuristic"
    if att.usage:
        tokens = int(att.usage.get("total_tokens", tokens))
    rate = 0.0 if cli == "ollama" else float(tcfg.get("usd_per_1k_tokens", 0.005))
    usd = round((tokens / 1000.0) * rate, 6)
    add_run_spend(repo_root, run_id, usd)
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
            "attempt": attempt_num,
            "tier": tier,
            "cli": cli,
            "model": att.model,
            "tokens": tokens,
            "measurement_source": src,
            "usd_estimate": usd,
            "elapsed_s": att.elapsed_s,
            "returncode": att.returncode,
            "timed_out": att.timed_out,
        },
        subtask_id=subtask_id,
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
    routes = load_routes(repo_root)
    defaults, tiers = routes.get("defaults", {}), routes.get("tiers", {})
    order = list(defaults.get("cascade_order", ["fast", "frontier"]))
    if preferred_tier and preferred_tier in order:
        order = [preferred_tier, *[t for t in order if t != preferred_tier]]
    hard_cap = float(defaults.get("hard_usd_cap", 2.00))
    attempts: list[RunAttempt] = []
    rejected: list[str] = []
    for tier in order:
        brief = get_run_briefing(repo_root, run_id)
        if brief and float(brief["run"].get("spend_usd", 0.0)) >= hard_cap:
            attempts.append(
                RunAttempt(
                    False,
                    tier,
                    "cap",
                    "cap",
                    "",
                    f"HARD_USD_CAP_REACHED: {hard_cap:.4f}",
                    125,
                    0.0,
                )
            )
            break
        tcfg = tiers.get(tier, {})
        cli = resolve_available_cli(
            cli_override if cli_override != "auto" else tcfg.get("cli", "auto")
        ) or (str(tcfg.get("cli", "agy")) if runner_override else None)
        if not cli:
            continue
        effort = str(tcfg.get("effort", "medium"))
        model = detect_cli_model(cli, str(tcfg.get("model", "")), effort=effort)
        mode = (
            tcfg.get("harness_mode", "heavy")
            if mode_override == "auto"
            else mode_override
        )
        prompt = prompt_builder(mode=mode, rejected=rejected)
        att = (
            runner_override(
                tier=tier,
                cli=cli,
                model=model,
                prompt=prompt,
                timeout_s=int(tcfg.get("timeout_s", 180)),
            )
            if runner_override
            else invoke_cli_subprocess(
                repo_root,
                wt_dir,
                run_id,
                cli=cli,
                prompt=prompt,
                model=model,
                effort=effort,
                timeout_s=int(tcfg.get("timeout_s", 180)),
                sandbox=sandbox,
                unattended=unattended,
                subtask_id=subtask_id,
                max_turns=int(tcfg.get("max_turns", 0)),
                internet_access=internet_access,
            )
        )
        att.tier = tier
        attempts.append(att)
        _record_attempt(
            repo_root,
            run_id,
            subtask_id,
            task_type,
            tier,
            cli,
            tcfg,
            prompt,
            att,
            len(attempts),
        )
        if att.ok:
            break
        rejected.append(
            f"{tier}/{cli}: exit={att.returncode} timeout={att.timed_out} {(att.stderr or att.stdout or '').strip()[:160]}"
        )
    if sum(1 for a in attempts if a.timed_out) >= 2 and not any(a.ok for a in attempts):
        for fb_cli in ("claude", "codex", "agy"):
            if shutil.which(fb_cli) and fb_cli not in {a.cli for a in attempts}:
                fb_prompt = prompt_builder(mode="minimal", rejected=rejected)
                att = (
                    runner_override(
                        tier="fallback",
                        cli=fb_cli,
                        model="default",
                        prompt=fb_prompt,
                        timeout_s=180,
                    )
                    if runner_override
                    else invoke_cli_subprocess(
                        repo_root,
                        wt_dir,
                        run_id,
                        cli=fb_cli,
                        prompt=fb_prompt,
                        sandbox=sandbox,
                        unattended=unattended,
                        subtask_id=subtask_id,
                        internet_access=internet_access,
                    )
                )
                att.tier = "fallback"
                attempts.append(att)
                _record_attempt(
                    repo_root,
                    run_id,
                    subtask_id,
                    task_type,
                    "fallback",
                    fb_cli,
                    {},
                    fb_prompt,
                    att,
                    len(attempts),
                )
                break
    return attempts
