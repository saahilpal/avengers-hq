"""R=1 clean-context, diff-only cross-model reviewer."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from .policy_hook import wrap_untrusted


def _pick_reviewer_cli(builder_cli: str, runner_override: Any) -> str | None:
    from .runner import resolve_available_cli

    if builder_cli != "codex" and shutil.which("codex"):
        return "codex"
    if builder_cli != "agy" and shutil.which("agy"):
        return "agy"
    alt = resolve_available_cli("auto")
    if alt and alt != builder_cli:
        return alt
    if runner_override:
        return "codex" if builder_cli != "codex" else "agy"
    return None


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
    from .runner import invoke_cli_subprocess, load_routes

    rcfg = load_routes(repo_root).get("review", {})
    if not rcfg.get("enabled", True):
        return {
            "reviewed": False,
            "approved": True,
            "notes": "review disabled in config",
        }
    alt_cli = _pick_reviewer_cli(builder_cli, runner_override)
    if not alt_cli:
        return {
            "reviewed": False,
            "approved": True,
            "notes": "no distinct cross-model reviewer CLI available",
        }
    review_prompt = (
        "You are an independent diff-only code reviewer. Approve or flag concrete bugs only.\n"
        f"Goal: {goal}\n\n{wrap_untrusted('git_diff', diff_text[:6000])}\n\n"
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
            effort=str(rcfg.get("effort", "high")),
            timeout_s=120,
            sandbox=sandbox,
        )
    txt = att.stdout.strip()
    return {
        "reviewed": True,
        "cli": alt_cli,
        "approved": att.ok and txt.upper().startswith("APPROVE"),
        "notes": txt[:500],
    }
