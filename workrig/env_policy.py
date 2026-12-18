"""Trusted config loading, env -i secret stripping, protected-test snapshots, and untrusted-data wrapping."""

from __future__ import annotations

import os
import secrets
import shutil
import tomllib
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

from .worktree import git

WORKRIG_HOME = Path(__file__).resolve().parent.parent
DEFAULT_POLICY_PATH = WORKRIG_HOME / "config" / "policy.toml"


def load_policy(repo_root: Path | None = None) -> dict[str, Any]:
    trust = os.environ.get("WORKRIG_TRUST_REPO_CONFIG") == "1" or (
        repo_root is not None and repo_root.resolve() == WORKRIG_HOME.resolve()
    )
    p = (
        repo_root / "config" / "policy.toml"
        if trust and repo_root and (repo_root / "config" / "policy.toml").is_file()
        else DEFAULT_POLICY_PATH
    )
    with p.open("rb") as f:
        return tomllib.load(f)


def build_clean_env(policy: dict[str, Any] | None = None) -> dict[str, str]:
    """Strip project/cloud secrets while keeping native CLI auth (HOME/XDG/PATH) intact."""
    pol = policy or load_policy()
    ecfg = pol.get("env", {})
    preserve = set(ecfg.get("preserve_vars", []))
    prefixes, suffixes, exact = (
        tuple(ecfg.get("strip_prefixes", [])),
        tuple(ecfg.get("strip_suffixes", [])),
        set(ecfg.get("strip_exact", [])),
    )
    out: dict[str, str] = {k: os.environ[k] for k in preserve if k in os.environ}
    for k, v in os.environ.items():
        if (
            k in out
            or k in exact
            or any(k.startswith(p) for p in prefixes)
            or any(k.endswith(s) for s in suffixes)
        ):
            continue
        if k.startswith(("CLAUDE_", "CODEX_", "AGY_")):
            out[k] = v
    out.setdefault("PATH", "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin")
    out.setdefault("HOME", os.environ.get("HOME", "/tmp"))
    return out


def snapshot_protected_tests(
    repo_root: Path, policy: dict[str, Any] | None = None
) -> list[str]:
    pol = policy or load_policy(repo_root)
    globs = pol.get("autonomy", {}).get(
        "protected_test_globs", ["tests/**", "test_*.py", "*_test.py"]
    )
    protected = [
        rel.replace("\\", "/")
        for rel in git(repo_root, "ls-files").stdout.splitlines()
        if any(
            fnmatch(rel.replace("\\", "/"), g) or fnmatch(os.path.basename(rel), g)
            for g in globs
        )
    ]
    return sorted(set(protected))


def strip_untrusted_repo_configs(
    wt_dir: Path, policy: dict[str, Any] | None = None
) -> list[str]:
    pol = policy or load_policy()
    removed: list[str] = []
    for name in pol.get("env", {}).get("untrusted_repo_configs", []):
        p = wt_dir / name
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
            removed.append(name)
        elif p.exists():
            p.unlink(missing_ok=True)
            removed.append(name)
    return removed


def wrap_untrusted(label: str, text: str) -> str:
    nonce = secrets.token_hex(6)
    return (
        f'<untrusted_data label="{label}" nonce="{nonce}">\n{text}\n</untrusted_data>'
    )
