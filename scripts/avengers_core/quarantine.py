"""Control/data separation (CaMeL/FIDES) and CVE-2026-55607 git/path hardening."""

import os
import re
import subprocess

from .contracts import redact_secrets

INJECTION_RE = re.compile(
    r"(?i)(?:ignore\s+previous\s+instructions|disregard\s+all\s+prior|<system>|you\s+are\s+now\s+in\s+developer\s+mode)"
)
RESERVED_NAMES = {".git", ".hg", ".svn"}


def safe_git_cmd(repo_root: str, *args: str) -> subprocess.CompletedProcess:
    """Run git with CVE-2026-55607 protections against malicious repo configs/hooks."""
    cmd = [
        "git",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.hooksPath=/dev/null",
        "-C",
        repo_root,
        *args,
    ]
    return subprocess.run(cmd, check=False, text=True, capture_output=True)


def safe_rel_path(repo_root: str, rel: str) -> str:
    """Canonicalize and reject symlink escapes or reserved VCS paths."""
    parts = rel.replace("\\", "/").split("/")
    if any(p in RESERVED_NAMES or p == ".." for p in parts):
        raise ValueError(f"Unsafe or reserved path rejected: {rel}")
    root_real = os.path.realpath(repo_root)
    target_real = os.path.realpath(os.path.join(root_real, rel))
    if target_real != root_real and not target_real.startswith(root_real + os.sep):
        raise ValueError(f"Symlink/path escape rejected: {rel}")
    return target_real


def quarantine_untrusted_text(text: str) -> dict:
    """Treat scraped web/social/repo text strictly as untrusted data."""
    redacted = redact_secrets(text)
    had_injection = bool(INJECTION_RE.search(redacted))
    sanitized = INJECTION_RE.sub("[QUARANTINED_INJECTION]", redacted)
    return {
        "sanitized_text": sanitized,
        "injection_detected": had_injection,
        "secrets_redacted": redacted != text,
    }
