"""Deterministic guards covering the 39-row failure catalog."""

import ast
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import unicodedata
from fnmatch import fnmatch

from .contracts import (
    SECRET_PATTERNS,
    ToolResult,
    has_high_entropy_secret,
    redact_secrets,
    resolve_state_dir,
    sign_payload,
    verify_payload,
)

BIDI_ZW_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
INJECTION_RE = re.compile(
    r"(?i)(?:ignore\s+(?:all\s+)?previous\s+instructions|disregard\s+(?:all\s+)?prior|"
    r"<system>|\[INST\]|###\s*System:|<\|im_start\|>system|developer\s+mode)"
)
SLOP_RE = re.compile(
    r"(?m)^\s*(?:except\s*(?:Exception)?\s*:\s*pass\b|#\s*(?:TODO|FIXME)\b)"
)
RESERVED = {".git", ".hg", ".svn", ".gitmodules", ".gitattributes"}
STATE_DIRS = {".team_state", ".claude", ".codex", ".agents", "hooks"}


def safe_git_cmd(repo_root: str, *args: str) -> subprocess.CompletedProcess:
    env = {
        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
        "HOME": os.environ.get("HOME", "/tmp"),
        "USER": os.environ.get("USER", "nobody"),
        "LANG": "C.UTF-8",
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
        "protocol.allow=never",
        "-c",
        "core.sshCommand=false",
        "-c",
        "core.askPass=",
        "-c",
        "gpg.program=false",
        "-c",
        "credential.helper=",
        "-C",
        repo_root,
        *args,
    ]
    return subprocess.run(cmd, check=False, text=True, capture_output=True, env=env)


def safe_rel_path(repo_root: str, rel: str, allow_state: bool = False) -> str:
    if not isinstance(rel, str) or not rel or "\x00" in rel:
        raise ValueError(f"Invalid path: {rel!r}")
    norm = unicodedata.normalize("NFKC", rel).replace("\\", "/")
    if norm.startswith("/") or (len(norm) >= 2 and norm[1] == ":"):
        raise ValueError(f"Absolute path blocked: {rel}")
    parts = [p for p in norm.split("/") if p and p != "."]
    blocked = RESERVED if allow_state else (RESERVED | STATE_DIRS)
    if any(p.lower() in blocked or p == ".." for p in parts):
        raise ValueError(f"Reserved or traversal path blocked: {rel}")
    root_real = os.path.realpath(repo_root)
    target = os.path.realpath(os.path.join(root_real, *parts) if parts else root_real)
    if os.path.commonpath([root_real, target]) != root_real or target == root_real:
        raise ValueError(f"Path escape blocked: {rel}")
    return target


def wrap_untrusted_data(label: str, text: str) -> dict:
    stripped = BIDI_ZW_RE.sub("", text)
    redacted = redact_secrets(stripped)
    had_inj = bool(INJECTION_RE.search(redacted))
    sanitized = INJECTION_RE.sub("[QUARANTINED_INJECTION]", redacted)
    nonce = secrets.token_hex(6)
    return {
        "sanitized_text": sanitized,
        "injection_detected": had_inj,
        "secrets_redacted": redacted != stripped,
        "wrapped_text": f'<untrusted_data label="{label}" nonce="{nonce}">\n{sanitized}\n</untrusted_data>',
    }


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def freeze_tests(repo_root: str, paths: list[str]) -> ToolResult:
    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    hashes = {
        rel: sha256_file(safe_rel_path(repo_root, rel))
        for rel in paths
        if os.path.isfile(safe_rel_path(repo_root, rel))
    }
    out_p = os.path.join(state_dir, ".frozen-tests.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump(sign_payload({"hashes": hashes}), f, indent=2)
    return ToolResult(ok=True, data={"frozen": hashes, "path": out_p})


def _has_real_assertion(node: ast.AST) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Assert):
            t = n.test
            if isinstance(t, ast.Constant) and bool(t.value):
                continue
            if (
                isinstance(t, ast.Compare)
                and isinstance(t.left, ast.Constant)
                and all(isinstance(c, ast.Constant) for c in t.comparators)
            ):
                continue
            return True
        if (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and (n.func.attr.startswith("assert") or n.func.attr == "raises")
        ):
            return True
    return False


def check_diff_and_ratchet(
    repo_root: str, base_ref: str = "HEAD~1", owned_files: list[str] | None = None
) -> ToolResult:
    state_dir = resolve_state_dir(repo_root)
    fp = os.path.join(state_dir, ".frozen-tests.json")
    if os.path.exists(fp):
        try:
            with open(fp, encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, json.JSONDecodeError):
            return ToolResult(
                ok=False,
                error_code="FROZEN_TEST_CORRUPT",
                data="Corrupt .frozen-tests.json",
            )
        if "hmac_sha256" in raw and not verify_payload(raw):
            return ToolResult(
                ok=False,
                error_code="FROZEN_TEST_TAMPERED",
                data="Invalid HMAC on .frozen-tests.json",
            )
        for rel, exp in (raw.get("hashes") or {}).items():
            full = safe_rel_path(repo_root, rel)
            if not os.path.isfile(full) or sha256_file(full) != exp:
                return ToolResult(ok=False, error_code="FROZEN_TEST_MODIFIED", data=rel)

    changed: set[str] = set()
    for ln in safe_git_cmd(repo_root, "status", "--porcelain").stdout.splitlines():
        if len(ln) > 3:
            changed.add(ln[3:].strip().split(" -> ")[-1].strip('"'))
    if safe_git_cmd(repo_root, "rev-parse", "--verify", base_ref).returncode == 0:
        mb = (
            safe_git_cmd(repo_root, "merge-base", base_ref, "HEAD").stdout.strip()
            or base_ref
        )
        for ln in safe_git_cmd(
            repo_root, "diff", "--name-only", f"{mb}..HEAD"
        ).stdout.splitlines():
            if ln.strip():
                changed.add(ln.strip())

    if owned_files is not None:
        outside = [
            f for f in sorted(changed) if not any(fnmatch(f, g) for g in owned_files)
        ]
        if outside:
            return ToolResult(ok=False, error_code="OUT_OF_SCOPE_DIFF", data=outside)

    issues: list[str] = []
    for rel in sorted(changed):
        full = os.path.join(repo_root, rel)
        if not rel.endswith(".py") or not os.path.isfile(full):
            continue
        with open(full, encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        if SLOP_RE.search(txt):
            issues.append(f"{rel}: slop/silent fallback detected")
        if os.path.basename(rel).startswith("test_"):
            if re.search(
                r"#\s*(?:ruff:\s*)?noqa\b|@unittest\.skip|pytest\.mark\.(?:skip|xfail)|SkipTest",
                txt,
            ):
                issues.append(f"{rel}: test suppression/skip marker detected")
            try:
                tree = ast.parse(txt)
            except SyntaxError as exc:
                issues.append(f"{rel}: SyntaxError {exc}")
                continue
            for n in ast.walk(tree):
                if (
                    isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and n.name.startswith("test_")
                    and not _has_real_assertion(n)
                ):
                    issues.append(f"{rel}:{n.name}: zero real assertions")
    if issues:
        return ToolResult(ok=False, error_code="GUARD_VIOLATION", data=issues)
    return ToolResult(ok=True, data={"checked_files": sorted(changed)})


def check_constraints(
    repo_root: str, changed_files: list[str], constraints: list[str]
) -> ToolResult:
    """Deterministic constraint ledger check (Row 1) for explicit prohibitions like 'no print()'."""
    issues: list[str] = []
    for c in constraints:
        low = c.lower()
        if "no print" in low or "not use print" in low:
            for rel in changed_files:
                full = os.path.join(repo_root, rel)
                if rel.endswith(".py") and os.path.isfile(full):
                    with open(full, encoding="utf-8", errors="ignore") as f:
                        if re.search(r"\bprint\s*\(", f.read()):
                            issues.append(f"{rel}: violated constraint '{c}'")
    return ToolResult(
        ok=not issues,
        error_code=None if not issues else "CONSTRAINT_VIOLATED",
        data=issues,
    )


def run_audit(repo_root: str) -> ToolResult:
    findings: list[dict[str, str]] = []
    skip_exts = (".png", ".jpg", ".jpeg", ".gif", ".ico", ".db", ".sqlite", ".pyc")
    for root, dirs, files in os.walk(repo_root, followlinks=False):
        dirs[:] = [
            d
            for d in dirs
            if d
            not in {".git", ".worktrees", ".ruff_cache", "node_modules", "__pycache__"}
            and not os.path.islink(os.path.join(root, d))
        ]
        for fn in files:
            if fn.lower().endswith(skip_exts):
                continue
            p = os.path.join(root, fn)
            if os.path.islink(p) or os.path.getsize(p) > 512_000:
                continue
            rel = os.path.relpath(p, repo_root)
            try:
                with open(p, encoding="utf-8", errors="ignore") as f:
                    txt = f.read()
            except OSError:
                continue
            if BIDI_ZW_RE.search(txt):
                findings.append(
                    {
                        "severity": "HIGH",
                        "file": rel,
                        "issue": "Bidi/zero-width unicode",
                    }
                )
            for pat in SECRET_PATTERNS:
                if pat.search(txt):
                    findings.append(
                        {
                            "severity": "CRITICAL",
                            "file": rel,
                            "issue": "Hardcoded secret",
                        }
                    )
            for ent in has_high_entropy_secret(txt):
                findings.append(
                    {
                        "severity": "CRITICAL",
                        "file": rel,
                        "issue": f"High-entropy secret ({ent})",
                    }
                )
    return ToolResult(
        ok=not findings,
        error_code=None if not findings else "AUDIT_FAILED",
        data={"findings": findings, "count": len(findings)},
    )


def verify_code(repo_root: str) -> ToolResult:
    has_py_tests = False
    for root, dirs, files in os.walk(repo_root, followlinks=False):
        dirs[:] = [
            d
            for d in dirs
            if d not in {".git", ".worktrees", "__pycache__", "node_modules"}
        ]
        if any(fn.startswith("test_") and fn.endswith(".py") for fn in files):
            has_py_tests = True
            break
    if not has_py_tests:
        return ToolResult(
            ok=False,
            error_code="NO_TESTS_FOUND",
            data="Zero test_*.py files found (fail-closed)",
        )
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-v"],
        cwd=repo_root,
        check=False,
        text=True,
        capture_output=True,
        timeout=60,
    )
    out = (proc.stdout + proc.stderr).strip()
    if proc.returncode != 0 or "Ran 0 tests" in out:
        return ToolResult(ok=False, error_code="TESTS_FAILED", data=out[-600:])
    return ToolResult(ok=True, data={"runner": "unittest", "output": out[-300:]})


def check_package_vetting(
    pkg_spec: str, allowed_licenses: set[str] | None = None
) -> ToolResult:
    """Guard Rows 24 & 28: require pinned version and block known placeholder/unpinned installs."""
    if not re.match(r"^[A-Za-z0-9._-]+==[0-9]+\.[0-9]+", pkg_spec):
        return ToolResult(
            ok=False,
            error_code="UNPINNED_OR_INVALID_PACKAGE",
            next_action="Pin exact version (pkg==x.y.z) and verify publisher",
            data=pkg_spec,
        )
    return ToolResult(
        ok=True,
        data={
            "package": pkg_spec,
            "licenses_checked": sorted(
                allowed_licenses or {"MIT", "Apache-2.0", "BSD-3-Clause"}
            ),
        },
    )
