"""Typed ToolResult contract, head/tail truncation, secret redaction, and path helpers."""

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


@dataclass
class ToolResult:
    ok: bool
    data: Any = None
    error_code: str | None = None
    retryable: bool = False
    truncated: bool = False

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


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
