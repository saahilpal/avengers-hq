"""Control/data separation (CaMeL/FIDES) and CVE-2026-55607 git/path hardening."""

import os
import re
import secrets
import subprocess
import unicodedata

from .contracts import redact_secrets

BIDI_ZW_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
INJECTION_RE = re.compile(
    r"(?i)(?:ignore\s+(?:all\s+)?previous\s+instructions|disregard\s+(?:all\s+)?prior|"
    r"<system>|\[INST\]|###\s*System:|<\|im_start\|>system|you\s+are\s+now\s+in\s+developer\s+mode)"
)
RESERVED_NAMES = {".git", ".hg", ".svn", ".gitmodules", ".gitattributes"}
STATE_RESERVED_NAMES = {
    ".hq",
    ".team",
    ".claude",
    ".gemini",
    ".cursor",
    ".vscode",
    "hooks",
}


def safe_git_cmd(repo_root: str, *args: str) -> subprocess.CompletedProcess:
    """Run git with minimal allowlisted env against malicious repo configs, hooks, and env overrides."""
    env = {
        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
        "HOME": os.environ.get("HOME", "/tmp"),
        "USER": os.environ.get("USER", "nobody"),
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "LC_ALL": "C.UTF-8",
        "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_ATTR_NOSYSTEM": "1",
        "GIT_ASKPASS": "",
        "SSH_ASKPASS": "",
    }
    cmd = [
        "git",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "protocol.ext.allow=never",
        "-c",
        "protocol.allow=never",
        "-c",
        "core.sshCommand=false",
        "-c",
        "core.askPass=",
        "-c",
        "core.gitProxy=",
        "-c",
        "gpg.program=false",
        "-c",
        "gpg.ssh.program=false",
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


def safe_rel_path(
    repo_root: str,
    rel: str,
    allow_root: bool = False,
    allow_state: bool = True,
) -> str:
    """Canonicalize and reject symlink escapes, absolute paths, or reserved VCS/state paths."""
    if not isinstance(rel, str) or not rel or "\x00" in rel:
        raise ValueError(f"Invalid path rejected: {rel!r}")
    norm_rel = unicodedata.normalize("NFKC", rel).replace("\\", "/")
    if norm_rel.startswith("/") or (len(norm_rel) >= 2 and norm_rel[1] == ":"):
        raise ValueError(f"Absolute path rejected: {rel}")
    parts = [p for p in norm_rel.split("/") if p and p != "."]
    blocked = RESERVED_NAMES if allow_state else (RESERVED_NAMES | STATE_RESERVED_NAMES)
    if any(p.lower() in blocked or p == ".." for p in parts):
        raise ValueError(f"Unsafe or reserved path rejected: {rel}")
    root_real = os.path.realpath(repo_root)
    target_real = os.path.realpath(
        os.path.join(root_real, *parts) if parts else root_real
    )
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


def wrap_untrusted_data(label: str, text: str) -> dict:
    """Isolate untrusted data inside a random-nonce XML boundary (CaMeL)."""
    q = quarantine_untrusted_text(text)
    nonce = secrets.token_hex(6)
    wrapped = (
        f'<untrusted_data label="{label}" nonce="{nonce}">\n'
        f"{q['sanitized_text']}\n"
        f"</untrusted_data>"
    )
    return {**q, "nonce": nonce, "wrapped_text": wrapped}
