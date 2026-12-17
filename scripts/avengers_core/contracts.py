"""Typed ToolResult, AssignmentContract, MessageEnvelope, truncation, redaction, and path helpers."""

import json
import os
import re
from dataclasses import asdict, dataclass
from typing import Any

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]{16,}"),
    re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"
    ),
]

VALID_HEROES = {
    "fury",
    "nick-fury",
    "stark",
    "iron-man",
    "thor",
    "loki",
    "widow",
    "black-widow",
    "punisher",
    "hulk",
    "spiderman",
    "spider-man",
    "strange",
    "doctor-strange",
    "cap",
    "captain-america",
    "shuri",
    "wanda",
    "scarlet-witch",
    "vision",
    "xavier",
    "professor-x",
    "wong",
    "daredevil",
    "hawkeye",
    "panther",
    "black-panther",
    "jarvis-lite",
}

VALID_MESSAGE_TYPES = {"ask", "answer", "handoff", "blocker", "disagree", "status"}


@dataclass
class ToolResult:
    ok: bool
    data: Any = None
    error_code: str | None = None
    retryable: bool = False
    truncated: bool = False

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


def validate_assignment(data: dict[str, Any]) -> tuple[bool, list[str]]:
    """Enforce complete Hero assignment contract before spawning any worker."""
    errors: list[str] = []
    required_str = (
        "task_id",
        "hero",
        "goal",
        "why",
        "context",
        "done_check",
        "report_to",
        "cmd",
    )
    for k in required_str:
        val = data.get(k)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"missing_or_empty:{k}")

    tid = str(data.get("task_id", ""))
    if tid and not re.match(r"^[A-Za-z0-9._-]+$", tid):
        errors.append("invalid_task_id")

    hero = str(data.get("hero", "")).lower()
    if hero and hero not in VALID_HEROES:
        errors.append(f"unknown_hero:{hero}")

    owned = data.get("owned_files")
    if (
        not isinstance(owned, list)
        or not owned
        or not all(isinstance(x, str) and x.strip() for x in owned)
    ):
        errors.append("missing_or_empty:owned_files")
    else:
        for g in owned:
            if g.startswith("/") or ".." in g.replace("\\", "/").split("/"):
                errors.append(f"unsafe_owned_file:{g}")

    for lk in ("tools", "skills"):
        v = data.get(lk)
        if not isinstance(v, list) or not v:
            errors.append(f"missing_or_empty:{lk}")

    limits = data.get("limits")
    if not isinstance(limits, dict):
        errors.append("missing_or_invalid:limits")
    else:
        timeout_s = limits.get("timeout_s")
        max_steps = limits.get("max_steps")
        if not isinstance(timeout_s, int) or not (1 <= timeout_s <= 600):
            errors.append("invalid_limits:timeout_s")
        if not isinstance(max_steps, int) or max_steps < 1:
            errors.append("invalid_limits:max_steps")

    return len(errors) == 0, errors


def validate_message_envelope(env: dict[str, Any]) -> tuple[bool, list[str]]:
    """Validate typed Maildir inbox envelope."""
    errors: list[str] = []
    for k in ("from_hero", "to_hero", "task_id", "body"):
        if not isinstance(env.get(k), str) or not env[k].strip():
            errors.append(f"missing_or_empty:{k}")
    mtype = env.get("type")
    if mtype not in VALID_MESSAGE_TYPES:
        errors.append(f"invalid_type:{mtype}")
    if not isinstance(env.get("reply_needed"), bool):
        errors.append("missing_bool:reply_needed")
    return len(errors) == 0, errors


def truncate_head_tail(
    text: str, max_chars: int = 4000, head_ratio: float = 0.3
) -> tuple[str, bool]:
    if len(text) <= max_chars:
        return text, False
    head_len = max(100, int(max_chars * head_ratio))
    tail_len = max(100, max_chars - head_len - 48)
    omitted = len(text) - head_len - tail_len
    return (
        f"{text[:head_len]}\n[... {omitted} chars truncated ...]\n{text[-tail_len:]}",
        True,
    )


def redact_secrets(text: str) -> str:
    out = text
    for pat in SECRET_PATTERNS:
        out = pat.sub("[REDACTED_SECRET]", out)
    return out


def resolve_state_dir(repo_root: str) -> str:
    hq_dir = os.path.join(repo_root, ".hq")
    return hq_dir if os.path.isdir(hq_dir) else os.path.join(repo_root, ".team")
