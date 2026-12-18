"""Human-gated self-improvement proposals for prompts and skills."""

from __future__ import annotations

import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Proposal:
    proposal_id: str
    title: str
    patch: str
    target: str
    eval_passed: bool = False


def make_proposal(title: str, patch: str, target: str) -> Proposal:
    if target not in {"prompt", "skill", "core"}:
        raise ValueError("target must be prompt, skill, or core")
    if not patch.strip():
        raise ValueError("proposal patch cannot be empty")
    return Proposal(f"proposal-{uuid.uuid4().hex[:10]}", title, patch, target)


def qualify(proposal: Proposal, eval_runner) -> Proposal:
    """Run the caller's deterministic eval and return an immutable qualified proposal."""
    return Proposal(proposal.proposal_id, proposal.title, proposal.patch, proposal.target, bool(eval_runner(proposal)))


def apply_proposal(root: Path, proposal: Proposal, *, human_approved: bool = False) -> dict[str, object]:
    if not proposal.eval_passed:
        return {"applied": False, "reason": "EVAL_FAILED"}
    if proposal.target == "core" and not human_approved:
        return {"applied": False, "reason": "HUMAN_APPROVAL_REQUIRED"}
    check = subprocess.run(["git", "apply", "--check", "-"], cwd=root, input=proposal.patch, text=True, capture_output=True, check=False)
    if check.returncode:
        return {"applied": False, "reason": "PATCH_INVALID", "stderr": check.stderr[-1000:]}
    applied = subprocess.run(["git", "apply", "-"], cwd=root, input=proposal.patch, text=True, capture_output=True, check=False)
    return {"applied": applied.returncode == 0, "reason": "APPLIED" if applied.returncode == 0 else "PATCH_FAILED", "stderr": applied.stderr[-1000:]}

