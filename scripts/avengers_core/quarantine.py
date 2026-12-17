"""Control/data separation (CaMeL/FIDES) and CVE-2026-55607 git/path hardening."""

import os
import re
import subprocess

from .contracts import redact_secrets

BIDI_ZW_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
INJECTION_RE = re.compile(
    r"(?i)(?:ignore\s+previous\s+instructions|disregard\s+all\s+prior|<system>|you\s+are\s+now\s+in\s+developer\s+mode)"
)
RESERVED_NAMES = {".git", ".hg", ".svn"}


def safe_git_cmd(repo_root: str, *args: str) -> subprocess.CompletedProcess:
    """Run git with CVE-2026-55607 protections against malicious repo configs, hooks, and env overrides."""
    env = os.environ.copy()
    for bad_var in (
        "GIT_SSH_COMMAND",
        "GIT_EXTERNAL_DIFF",
        "GIT_PAGER",
        "GIT_EDITOR",
        "GIT_EXEC_PATH",
    ):
        env.pop(bad_var, None)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    cmd = [
        "git",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "protocol.ext.allow=never",
        "-c",
        "core.sshCommand=false",
        "-c",
        "credential.helper=",
        "-c",
        "diff.external=",
        "-c",
        "core.pager=cat",
        "-C",
        repo_root,
        *args,
    ]
    return subprocess.run(cmd, check=False, text=True, capture_output=True, env=env)


def safe_rel_path(repo_root: str, rel: str, allow_root: bool = False) -> str:
    """Canonicalize and reject symlink escapes or reserved VCS paths."""
    parts = rel.replace("\\", "/").split("/")
    if any(p.lower() in RESERVED_NAMES or p == ".." for p in parts):
        raise ValueError(f"Unsafe or reserved path rejected: {rel}")
    root_real = os.path.realpath(repo_root)
    target_real = os.path.realpath(os.path.join(root_real, rel))
    if os.path.commonpath([root_real, target_real]) != root_real:
        raise ValueError(f"Symlink/path escape rejected: {rel}")
    if not allow_root and target_real == root_real:
        raise ValueError(f"Root path rejected: {rel}")
    return target_real


def quarantine_untrusted_text(text: str) -> dict:
    """Treat scraped web/social/repo text strictly as untrusted data."""
    stripped = BIDI_ZW_RE.sub("", text)
    redacted = redact_secrets(stripped)
    had_injection = bool(INJECTION_RE.search(redacted))
    sanitized = INJECTION_RE.sub("[QUARANTINED_INJECTION]", redacted)
    return {
        "sanitized_text": sanitized,
        "injection_detected": had_injection,
        "secrets_redacted": redacted != stripped,
    }
