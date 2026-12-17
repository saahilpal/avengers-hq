"""Typed ToolResult, single-source HERO_REGISTRY, AssignmentContract, MessageEnvelope, truncation, redaction, and path helpers."""

import hashlib
import hmac
import json
import math
import os
import re
import secrets
from dataclasses import asdict, dataclass
from typing import Any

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

# Single-word canonical Hero registry matching .agents/*/agents/<name>.md
HERO_REGISTRY: dict[str, dict[str, str]] = {
    "cap": {
        "desc": "Captain America (Leadership): Avengers Team Leader, strategist, and sole human interface.",
        "tools": "Read, Grep, Glob, Bash",
        "model": "sonnet",
        "path": ".agents/leadership/agents/cap.md",
    },
    "fury": {
        "desc": "Nick Fury (Product): Specs, threat intel, and frozen acceptance criteria lead.",
        "tools": "Read, Grep, Glob",
        "model": "sonnet",
        "path": ".agents/product/agents/fury.md",
    },
    "stark": {
        "desc": "Iron Man (Forge): Chief Architect for system design, context pipelines, and Jarvis-Lite.",
        "tools": "Read, Grep, Glob, Bash",
        "model": "sonnet",
        "path": ".agents/forge/agents/stark.md",
    },
    "thor": {
        "desc": "Thor (Forge): Lead Builder for TDD implementation, performance, and releases.",
        "tools": "Read, Edit, Write, Grep, Glob, Bash",
        "model": "sonnet",
        "path": ".agents/forge/agents/thor.md",
    },
    "loki": {
        "desc": "Loki (Chaos): Edge-case breaker hunting race conditions and failure modes.",
        "tools": "Read, Grep, Glob",
        "model": "sonnet",
        "path": ".agents/chaos/agents/loki.md",
    },
    "widow": {
        "desc": "Black Widow (Chaos): Security guardian for auth boundaries, secrets, and quarantine.",
        "tools": "Read, Grep, Glob, Bash",
        "model": "sonnet",
        "path": ".agents/chaos/agents/widow.md",
    },
    "punisher": {
        "desc": "Punisher (Chaos): Red-team gap hunter for CI/CD, APIs, hooks, and eval locks.",
        "tools": "Read, Grep, Glob, Bash",
        "model": "sonnet",
        "path": ".agents/chaos/agents/punisher.md",
    },
    "hulk": {
        "desc": "Hulk (Chaos): Human-only emergency specialist and Red-Green Smash TDD enforcer.",
        "tools": "Read, Edit, Write, Grep, Glob, Bash",
        "model": "sonnet",
        "path": ".agents/chaos/agents/hulk.md",
    },
    "spiderman": {
        "desc": "Spider-Man (Research): Tech and OSS scout for docs, repos, and benchmarks.",
        "tools": "Read, Grep, Glob, WebSearch, WebFetch",
        "model": "haiku",
        "path": ".agents/research/agents/spiderman.md",
    },
    "strange": {
        "desc": "Doctor Strange (Research): Primary-source fact-checker verifying claims.",
        "tools": "Read, Grep, Glob, WebSearch, WebFetch",
        "model": "sonnet",
        "path": ".agents/research/agents/strange.md",
    },
    "shuri": {
        "desc": "Shuri (Design): UX architect mapping flows, edge states, and interaction clarity.",
        "tools": "Read, Grep, Glob",
        "model": "sonnet",
        "path": ".agents/design/agents/shuri.md",
    },
    "wanda": {
        "desc": "Scarlet Witch (Design): Design systems and WCAG AA accessibility specialist.",
        "tools": "Read, Grep, Glob",
        "model": "sonnet",
        "path": ".agents/design/agents/wanda.md",
    },
    "vision": {
        "desc": "Vision (Archive): Decision log, scorecard, and verification ledger keeper.",
        "tools": "Read, Grep, Glob",
        "model": "sonnet",
        "path": ".agents/archive/agents/vision.md",
    },
    "xavier": {
        "desc": "Professor X (Archive): CoALA 3-layer memory curator and AST staleness pruner.",
        "tools": "Read, Grep, Glob",
        "model": "sonnet",
        "path": ".agents/archive/agents/xavier.md",
    },
    "wong": {
        "desc": "Wong (Archive): Meeting minutes scribe, changelog, and runbook keeper.",
        "tools": "Read, Grep, Glob",
        "model": "haiku",
        "path": ".agents/archive/agents/wong.md",
    },
    "daredevil": {
        "desc": "Daredevil (Assurance): Fresh-context truth veto checking raw proof and diffs.",
        "tools": "Read, Grep, Glob, Bash",
        "model": "sonnet",
        "path": ".agents/assurance/agents/daredevil.md",
    },
    "hawkeye": {
        "desc": "Hawkeye (Assurance): Eval, test-assertion, and regression veto auditor.",
        "tools": "Read, Grep, Glob, Bash",
        "model": "sonnet",
        "path": ".agents/assurance/agents/hawkeye.md",
    },
    "panther": {
        "desc": "Black Panther (Assurance): Security and release veto blocking unsafe merges.",
        "tools": "Read, Grep, Glob, Bash",
        "model": "sonnet",
        "path": ".agents/assurance/agents/panther.md",
    },
}

VALID_HEROES = set(HERO_REGISTRY.keys()) | {"jarvis-lite"}
MANAGER_HEROES = {"cap"}
HERO_TIER = {
    "cap": 1,  # Commander (Leadership) - never writes code directly, delegates to all
    "fury": 2,
    "stark": 2,
    "shuri": 2,
    "spiderman": 2,
    "loki": 2,
    "vision": 2,
    "daredevil": 2,  # Dept Leads
    "thor": 3,
    "wanda": 3,
    "strange": 3,
    "widow": 3,
    "punisher": 3,
    "hulk": 3,
    "xavier": 3,
    "wong": 3,
    "hawkeye": 3,
    "panther": 3,
    "jarvis-lite": 4,
}
VALID_MESSAGE_TYPES = {"ask", "answer", "handoff", "blocker", "disagree", "status"}


def is_valid_hero(hero: str, repo_root: str | None = None) -> bool:
    h = hero.lower()
    if h in VALID_HEROES:
        return True
    if repo_root:
        spec_dir = os.path.join(resolve_state_dir(repo_root), "specialists")
        if os.path.isfile(os.path.join(spec_dir, f"{h}.md")):
            return True
    return False


def can_call_hero(
    from_hero: str, to_hero: str, repo_root: str | None = None
) -> tuple[bool, str]:
    """Enforce proper hierarchy: any Hero can call peers, lower tiers, or escalate to Lead/Commander."""
    fh, th = from_hero.lower(), to_hero.lower()
    if not is_valid_hero(fh, repo_root) or not is_valid_hero(th, repo_root):
        return False, f"Unknown hero in call: {fh} -> {th}"
    if fh == th:
        return False, "Hero cannot call itself"
    if th == "hulk":
        return fh == "cap", "Hulk can only be called by Commander (cap) on boss order"
    return True, f"tier_{HERO_TIER.get(fh, 3)}->tier_{HERO_TIER.get(th, 3)}"


@dataclass
class ToolResult:
    ok: bool
    data: Any = None
    error_code: str | None = None
    retryable: bool = False
    truncated: bool = False
    next_action: str | None = None
    location: str | None = None
    pagination: dict[str, Any] | None = None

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
    if hero in MANAGER_HEROES:
        errors.append(f"manager_cannot_execute:{hero}")
    elif hero and hero not in VALID_HEROES:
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
        if (
            not isinstance(timeout_s, int)
            or isinstance(timeout_s, bool)
            or not (1 <= timeout_s <= 600)
        ):
            errors.append("invalid_limits:timeout_s")
        if (
            not isinstance(max_steps, int)
            or isinstance(max_steps, bool)
            or max_steps < 1
        ):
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
    if max_chars < 248:
        return text[:max_chars], True
    head_len = max(100, int(max_chars * head_ratio))
    tail_len = max(100, max_chars - head_len - 48)
    omitted = len(text) - head_len - tail_len
    return (
        f"{text[:head_len]}\n[... {omitted} chars truncated ...]\n{text[-tail_len:]}",
        True,
    )


def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq: dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def has_high_entropy_secret(text: str) -> list[str]:
    """Detect high-entropy tokens near secret assignment keywords."""
    hits: list[str] = []
    ctx_re = re.compile(
        r"(?i)(?:secret|token|password|passwd|api[_-]?key|auth|credential)\s*[:=]\s*['\"]?([A-Za-z0-9+/=_-]{20,})['\"]?"
    )
    for m in ctx_re.finditer(text):
        tok = m.group(1)
        if tok.startswith("[REDACTED"):
            continue
        is_hex = bool(re.fullmatch(r"[0-9a-fA-F]{32,}", tok))
        ent = _shannon_entropy(tok)
        if (is_hex and ent >= 3.0) or (not is_hex and ent >= 4.2):
            hits.append(tok[:8] + "...")
    return hits


def redact_secrets(text: str) -> str:
    out = text
    for pat in SECRET_PATTERNS:
        out = pat.sub("[REDACTED_SECRET]", out)
    return out


def get_hmac_key() -> bytes:
    """Load or create out-of-band 32-byte HMAC key outside target repos."""
    import tempfile

    candidates = [
        os.environ.get("AVENGERS_HMAC_KEY_PATH") or "",
        os.path.expanduser("~/.config/avengers/hmac.key"),
        os.path.join(tempfile.gettempdir(), f"avengers-hmac-{os.getuid()}.key"),
    ]
    for key_path in candidates:
        if not key_path:
            continue
        if os.path.isfile(key_path):
            try:
                with open(key_path, "rb") as f:
                    raw = f.read().strip()
                if len(raw) >= 32:
                    return raw[:32]
            except OSError:
                continue
        try:
            key_dir = os.path.dirname(key_path)
            if not os.path.isdir(key_dir):
                os.makedirs(key_dir, exist_ok=True)
            key = secrets.token_hex(32).encode("ascii")
            fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                os.write(fd, key)
            finally:
                os.close(fd)
            return key[:32]
        except OSError:
            continue
    raise OSError("Unable to read or create out-of-band HMAC key")


def sign_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Attach out-of-band HMAC-SHA256 signature to a dict payload."""
    body = {k: v for k, v in payload.items() if k != "hmac_sha256"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig = hmac.new(get_hmac_key(), canonical, hashlib.sha256).hexdigest()
    return {**body, "hmac_sha256": sig}


def verify_payload(payload: dict[str, Any]) -> bool:
    """Verify HMAC-SHA256 signature using constant-time comparison."""
    sig = str(payload.get("hmac_sha256") or "")
    if not sig:
        return False
    body = {k: v for k, v in payload.items() if k != "hmac_sha256"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    expected = hmac.new(get_hmac_key(), canonical, hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected)


def resolve_state_dir(repo_root: str) -> str:
    hq_dir = os.path.join(repo_root, ".hq")
    if os.path.isdir(hq_dir):
        return hq_dir
    # If inside a git worktree (.worktrees/<task_id>), resolve main repo's .hq/
    norm = os.path.abspath(repo_root).replace("\\", "/")
    if "/.worktrees/" in norm:
        main_root = norm.split("/.worktrees/", 1)[0]
        main_hq = os.path.join(main_root, ".hq")
        if os.path.isdir(main_hq):
            return main_hq
    return os.path.join(repo_root, ".team")
