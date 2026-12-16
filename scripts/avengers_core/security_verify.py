"""Security audit (`avengers audit`) and anti-reward-hacking verifier (`avengers verify`)."""

import ast
import hashlib
import json
import os
import re
import subprocess

from .contracts import (
    SECRET_PATTERNS,
    ToolResult,
    resolve_state_dir,
    truncate_head_tail,
)

BIDI_ZW_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
HTML_SMUGGLE_RE = re.compile(
    r"<!--[\s\S]*?(?:ignore\s+previous|tool_call|curl\s+|rm\s+-rf)[\s\S]*?-->",
    re.IGNORECASE,
)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_audit(repo_root: str) -> ToolResult:
    findings = []
    # 1. Scan .mcp.json for OWASP MCP03 / hidden unicode / HTML smuggling / wildcards
    mcp_path = os.path.join(repo_root, ".mcp.json")
    if os.path.exists(mcp_path):
        with open(mcp_path, encoding="utf-8") as f:
            txt = f.read()
        if BIDI_ZW_RE.search(txt):
            findings.append(
                {
                    "severity": "HIGH",
                    "file": ".mcp.json",
                    "issue": "Zero-width/bidi Unicode detected (MCP03)",
                }
            )
        if HTML_SMUGGLE_RE.search(txt):
            findings.append(
                {
                    "severity": "HIGH",
                    "file": ".mcp.json",
                    "issue": "HTML comment instruction smuggling detected",
                }
            )
        if '"*"' in txt:
            findings.append(
                {
                    "severity": "MEDIUM",
                    "file": ".mcp.json",
                    "issue": "Wildcard permission in .mcp.json",
                }
            )

    # 2. Scan settings & tracked config files for hardcoded secrets
    for root, dirs, files in os.walk(repo_root):
        dirs[:] = [
            d
            for d in dirs
            if d not in {".git", ".worktrees", ".synap", "node_modules", "__pycache__"}
        ]
        for fn in files:
            if not fn.endswith(
                (".json", ".toml", ".py", ".sh", ".env", ".yml", ".yaml")
            ):
                continue
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, repo_root)
            try:
                with open(p, encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except OSError:
                continue
            if BIDI_ZW_RE.search(content):
                findings.append(
                    {
                        "severity": "HIGH",
                        "file": rel,
                        "issue": "Zero-width/bidi Unicode character",
                    }
                )
            for pat in SECRET_PATTERNS:
                if pat.search(content):
                    findings.append(
                        {
                            "severity": "CRITICAL",
                            "file": rel,
                            "issue": f"Potential hardcoded secret ({pat.pattern[:24]})",
                        }
                    )

    ok = not any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings)
    return ToolResult(
        ok=ok,
        data={"findings": findings, "count": len(findings)},
        error_code=None if ok else "AUDIT_FAILED",
    )


def freeze_tests(repo_root: str, paths: list[str]) -> ToolResult:
    state_dir = resolve_state_dir(repo_root)
    os.makedirs(state_dir, exist_ok=True)
    frozen = {}
    for rel in paths:
        full = os.path.join(repo_root, rel)
        if os.path.exists(full):
            frozen[rel] = sha256_file(full)
    out_path = os.path.join(state_dir, ".frozen-tests.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(frozen, f, indent=2)
    return ToolResult(ok=True, data={"frozen": frozen, "path": out_path})


def _check_python_test_ratchet(path: str) -> list[str]:
    issues = []
    with open(path, encoding="utf-8", errors="ignore") as f:
        txt = f.read()
    if "# noqa" in txt or "pytest.mark.skip" in txt or "pytest.mark.xfail" in txt:
        issues.append(f"{path}: suppression/skip marker added (# noqa / skip / xfail)")
    try:
        tree = ast.parse(txt)
    except SyntaxError as exc:
        return [f"{path}: SyntaxError ({exc})"]
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            has_assert = any(isinstance(n, ast.Assert) for n in ast.walk(node))
            if not has_assert and "assert" not in ast.unparse(node):
                issues.append(
                    f"{path}:{node.name}: test function has zero assertions (test theater)"
                )
    return issues


def cmd_verify(repo_root: str, hq_root: str) -> ToolResult:
    state_dir = resolve_state_dir(repo_root)
    frozen_path = os.path.join(state_dir, ".frozen-tests.json")
    if os.path.exists(frozen_path):
        with open(frozen_path, encoding="utf-8") as f:
            frozen = json.load(f)
        for rel, expected_hash in frozen.items():
            full = os.path.join(repo_root, rel)
            if not os.path.exists(full) or sha256_file(full) != expected_hash:
                return ToolResult(
                    ok=False,
                    error_code="SPEC_CONFLICT",
                    data=f"Frozen acceptance test modified or missing: {rel}",
                )

    # AST test-theater ratchet on changed test files
    diff = subprocess.run(
        ["git", "-C", repo_root, "diff", "--name-only"],
        check=False,
        text=True,
        capture_output=True,
    ).stdout.splitlines()
    ratchet_issues = []
    for rel in diff:
        if rel.endswith(".py") and ("test_" in rel or rel.startswith("tests/")):
            full = os.path.join(repo_root, rel)
            if os.path.exists(full):
                ratchet_issues.extend(_check_python_test_ratchet(full))
    if ratchet_issues:
        return ToolResult(
            ok=False, error_code="TEST_THEATER_DETECTED", data=ratchet_issues
        )

    # RunHQ validator if in Central HQ, else auto-detect project test runners
    if os.path.abspath(repo_root) == os.path.abspath(hq_root):
        r = subprocess.run(
            ["python3", os.path.join(hq_root, "scripts/validate-hq.py")],
            check=False,
            text=True,
            capture_output=True,
        )
        out, trunc = truncate_head_tail(r.stdout + r.stderr)
        return ToolResult(
            ok=r.returncode == 0,
            data=out,
            error_code=None if r.returncode == 0 else "VERIFY_FAILED",
            truncated=trunc,
        )

    outputs = []
    for cond, cmd in [
        (
            os.path.exists(os.path.join(repo_root, "pyproject.toml"))
            or os.path.exists(os.path.join(repo_root, "pytest.ini")),
            ["pytest"],
        ),
        (os.path.exists(os.path.join(repo_root, "package.json")), ["npm", "test"]),
        (os.path.exists(os.path.join(repo_root, "go.mod")), ["go", "test", "./..."]),
        (os.path.exists(os.path.join(repo_root, "Cargo.toml")), ["cargo", "test"]),
        (os.path.exists(os.path.join(repo_root, "Package.swift")), ["swift", "test"]),
    ]:
        if cond:
            r = subprocess.run(
                cmd, cwd=repo_root, check=False, text=True, capture_output=True
            )
            out, trunc = truncate_head_tail(r.stdout + r.stderr)
            outputs.append(
                {
                    "cmd": " ".join(cmd),
                    "rc": r.returncode,
                    "output": out,
                    "truncated": trunc,
                }
            )
            if r.returncode != 0:
                return ToolResult(
                    ok=False, error_code="TESTS_FAILED", data=outputs, truncated=trunc
                )
    return ToolResult(
        ok=True,
        data=outputs or "No project test runner detected; frozen checks passed.",
    )
