"""Neutral department registry, AssignmentContract, ToolResult, secret patterns, and HMAC helpers."""

import hashlib
import hmac
import json
import math
import os
import re
import secrets
import tempfile
from dataclasses import asdict, dataclass
from typing import Any

DEPARTMENTS: dict[str, dict[str, Any]] = {
    "lead": {
        "owns": "intake, plan, delegation, report",
        "skills": ["orchestration", "cutoff"],
    },
    "product": {
        "owns": "requirements, acceptance checks",
        "skills": ["requirements", "scope-control"],
    },
    "research": {
        "owns": "facts, current docs, options",
        "skills": ["docs-lookup", "web-research", "debate"],
    },
    "architecture": {
        "owns": "structure, contracts, data",
        "skills": [
            "system-design",
            "api-contracts",
            "data-modeling",
            "decision-records",
        ],
    },
    "engineering": {
        "owns": "implementation",
        "skills": [
            "codebase-navigation",
            "python-backend",
            "typescript-react",
            "sql-migrations",
            "refactoring",
        ],
    },
    "design": {
        "owns": "screens and flows",
        "skills": ["ui-design", "accessibility", "ux-states"],
    },
    "quality": {
        "owns": "proof that it works",
        "skills": [
            "tdd-worktree",
            "test-quality",
            "code-review",
            "verification-ratchet",
            "judge",
        ],
    },
    "debugging": {
        "owns": "root causes, speed",
        "skills": ["systematic-debugging", "performance"],
    },
    "security": {
        "owns": "abuse, secrets, supply chain",
        "skills": [
            "security-audit",
            "threat-modeling",
            "dependency-vetting",
            "secrets",
        ],
    },
    "operations": {
        "owns": "git, CI, release",
        "skills": ["git-workflow", "ci-cd", "release-rollback", "observability"],
    },
    "knowledge": {
        "owns": "docs, lessons, skills",
        "skills": ["docs-writing", "lessons", "skill-authoring"],
    },
}

SECRET_PATTERNS = [
    re.compile(r"\bsk-(?:live|test|proj|ant)?-?[A-Za-z0-9_-]{16,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}"),
    re.compile(r"\bxox[bpoa]-[0-9A-Za-z-]{10,}"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    re.compile(r"(?i)\b(?:postgres|mysql|mongodb|redis)://[^:\s]+:[^@\s]+@"),
    re.compile(r"(?i)(?:bearer|basic)\s+[A-Za-z0-9._\-+/=]{16,}"),
    re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"
    ),
]


@dataclass
class ToolResult:
    ok: bool
    data: Any = None
    error_code: str | None = None
    next_action: str | None = None
    location: str | None = None
    retryable: bool = False

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


def resolve_state_dir(repo_root: str) -> str:
    team_dir = os.path.join(repo_root, ".team_state")
    if os.path.isdir(team_dir):
        return team_dir
    norm = os.path.abspath(repo_root).replace("\\", "/")
    if "/.worktrees/" in norm:
        main_state = os.path.join(norm.split("/.worktrees/", 1)[0], ".team_state")
        if os.path.isdir(main_state):
            return main_state
    return team_dir


def validate_assignment(data: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    for k in (
        "task_id",
        "department",
        "goal",
        "context",
        "done_check",
        "model_tier",
        "result_format",
    ):
        val = data.get(k)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"missing_or_empty:{k}")
    dept = str(data.get("department", "")).lower()
    if dept and dept not in DEPARTMENTS:
        errors.append(f"unknown_department:{dept}")
    for k in ("constraints", "owned_files", "tools", "skills"):
        val = data.get(k)
        if not isinstance(val, list) or (k != "constraints" and not val):
            errors.append(f"missing_or_empty_list:{k}")
    if isinstance(data.get("skills"), list) and len(data["skills"]) > 3:
        errors.append("too_many_skills_max_3")
    lim = data.get("budget")
    if not isinstance(lim, dict) or "max_steps" not in lim:
        errors.append("missing_budget:max_steps")
    return len(errors) == 0, errors


def redact_secrets(text: str) -> str:
    out = text
    for pat in SECRET_PATTERNS:
        out = pat.sub("[REDACTED_SECRET]", out)
    return out


def has_high_entropy_secret(text: str) -> list[str]:
    hits: list[str] = []
    ctx = re.compile(
        r"(?i)(?:secret|token|password|api[_-]?key|auth)\s*[:=]\s*['\"]?([A-Za-z0-9+/=_-]{20,})['\"]?"
    )
    for m in ctx.finditer(text):
        tok = m.group(1)
        if tok.startswith("[REDACTED"):
            continue
        freq: dict[str, int] = {}
        for c in tok:
            freq[c] = freq.get(c, 0) + 1
        ent = -sum((v / len(tok)) * math.log2(v / len(tok)) for v in freq.values())
        if (re.fullmatch(r"[0-9a-fA-F]{32,}", tok) and ent >= 3.0) or ent >= 4.2:
            hits.append(tok[:8] + "...")
    return hits


def get_hmac_key() -> bytes:
    candidates = [
        os.environ.get("TEAM_HMAC_KEY_PATH") or "",
        os.path.expanduser("~/.config/team-harness/hmac.key"),
        os.path.join(tempfile.gettempdir(), f"team-hmac-{os.getuid()}.key"),
    ]
    for p in candidates:
        if not p:
            continue
        if os.path.isfile(p):
            try:
                with open(p, "rb") as kf:
                    raw = kf.read().strip()
                if len(raw) >= 32:
                    return raw[:32]
            except OSError:
                continue
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            key = secrets.token_hex(32).encode("ascii")
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                os.write(fd, key)
            finally:
                os.close(fd)
            return key[:32]
        except OSError:
            continue
    raise OSError("Unable to initialize HMAC key")


def sign_payload(payload: dict[str, Any]) -> dict[str, Any]:
    body = {k: v for k, v in payload.items() if k != "hmac_sha256"}
    canon = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig = hmac.new(get_hmac_key(), canon, hashlib.sha256).hexdigest()
    return {**body, "hmac_sha256": sig}


def verify_payload(payload: dict[str, Any]) -> bool:
    sig = str(payload.get("hmac_sha256") or "")
    if not sig:
        return False
    body = {k: v for k, v in payload.items() if k != "hmac_sha256"}
    canon = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    expected = hmac.new(get_hmac_key(), canon, hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected)
