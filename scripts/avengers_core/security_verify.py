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
from .quarantine import BIDI_ZW_RE, safe_git_cmd, safe_rel_path

HTML_SMUGGLE_RE = re.compile(
    r"<!--[\s\S]*?(?:ignore\s+previous|tool_call|curl\s+|rm\s+-rf)[\s\S]*?-->",
    re.IGNORECASE,
)
MCP_FILES = (".mcp.json", ".cursor/mcp.json", ".vscode/mcp.json")
SENSITIVE_EXTS = (
    ".json",
    ".toml",
    ".py",
    ".sh",
    ".env",
    ".yml",
    ".yaml",
    ".npmrc",
    ".pypirc",
    ".pem",
    ".key",
)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_audit(repo_root: str) -> ToolResult:
    findings = []
    for rel_mcp in MCP_FILES:
        mcp_path = os.path.join(repo_root, rel_mcp)
        if os.path.isfile(mcp_path) and not os.path.islink(mcp_path):
            try:
                with open(mcp_path, encoding="utf-8", errors="ignore") as f:
                    txt = f.read()
            except OSError:
                continue
            if BIDI_ZW_RE.search(txt):
                findings.append(
                    {
                        "severity": "HIGH",
                        "file": rel_mcp,
                        "issue": "Zero-width/bidi Unicode detected (MCP03)",
                    }
                )
            if HTML_SMUGGLE_RE.search(txt):
                findings.append(
                    {
                        "severity": "HIGH",
                        "file": rel_mcp,
                        "issue": "HTML comment instruction smuggling detected",
                    }
                )
            if '"*"' in txt:
                findings.append(
                    {
                        "severity": "MEDIUM",
                        "file": rel_mcp,
                        "issue": f"Wildcard permission in {rel_mcp}",
                    }
                )

    for root, dirs, files in os.walk(repo_root, followlinks=False):
        dirs[:] = [
            d
            for d in dirs
            if d not in {".git", ".worktrees", ".synap", "node_modules", "__pycache__"}
        ]
        for fn in files:
            low = fn.lower()
            if not (low.endswith(SENSITIVE_EXTS) or low.startswith(".env")):
                continue
            p = os.path.join(root, fn)
            if os.path.islink(p):
                continue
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
        full = safe_rel_path(repo_root, rel)
        if os.path.isfile(full):
            frozen[rel] = sha256_file(full)
    out_path = os.path.join(state_dir, ".frozen-tests.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(frozen, f, indent=2)
    return ToolResult(ok=True, data={"frozen": frozen, "path": out_path})


def _node_has_assertion(node: ast.AST) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Assert):
            return True
        if (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and (n.func.attr.startswith("assert") or n.func.attr == "raises")
        ):
            return True
    return False


def _check_python_test_ratchet(path: str) -> list[str]:
    issues = []
    with open(path, encoding="utf-8", errors="ignore") as f:
        txt = f.read()
    if re.search(
        r"#\s*(?:ruff:\s*)?noqa\b|pytest\.mark\.(?:skip|xfail)|@unittest\.skip|pytest\.skip\(",
        txt,
    ):
        issues.append(f"{path}: suppression/skip marker added (# noqa / skip / xfail)")
    try:
        tree = ast.parse(txt)
    except SyntaxError as exc:
        return [f"{path}: SyntaxError ({exc})"]
    for node in ast.walk(tree):
        if (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name.startswith("test_")
            and not _node_has_assertion(node)
        ):
            issues.append(
                f"{path}:{node.name}: test function has zero assertions (test theater)"
            )
    return issues


def check_frozen_and_ratchet(repo_root: str) -> ToolResult:
    state_dir = resolve_state_dir(repo_root)
    frozen_path = os.path.join(state_dir, ".frozen-tests.json")
    if os.path.exists(frozen_path):
        try:
            with open(frozen_path, encoding="utf-8") as f:
                frozen = json.load(f)
        except (OSError, json.JSONDecodeError):
            return ToolResult(
                ok=False, error_code="SPEC_CONFLICT", data="Corrupt .frozen-tests.json"
            )
        for rel, expected_hash in frozen.items():
            try:
                full = safe_rel_path(repo_root, rel)
            except ValueError as exc:
                return ToolResult(ok=False, error_code="SPEC_CONFLICT", data=str(exc))
            if not os.path.isfile(full) or sha256_file(full) != expected_hash:
                return ToolResult(
                    ok=False,
                    error_code="SPEC_CONFLICT",
                    data=f"Frozen acceptance test modified or missing: {rel}",
                )

    changed_files: set[str] = set()
    for line in safe_git_cmd(repo_root, "status", "--porcelain").stdout.splitlines():
        if len(line) > 3:
            changed_files.add(line[3:].strip().strip('"').split(" -> ")[-1].strip('"'))
    if safe_git_cmd(repo_root, "rev-parse", "--verify", "HEAD~1").returncode == 0:
        diff_lines = safe_git_cmd(
            repo_root, "diff", "--name-only", "HEAD~1..HEAD"
        ).stdout.splitlines()
    else:
        diff_lines = safe_git_cmd(
            repo_root, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"
        ).stdout.splitlines()
    for line in diff_lines:
        if line.strip():
            changed_files.add(line.strip())

    ratchet_issues = []
    for rel in sorted(changed_files):
        fn = os.path.basename(rel)
        if rel.endswith(".py") and (
            fn.startswith("test_")
            or fn.endswith("_test.py")
            or rel.startswith(("tests/", "test/"))
        ):
            try:
                full = safe_rel_path(repo_root, rel)
                if os.path.isfile(full):
                    ratchet_issues.extend(_check_python_test_ratchet(full))
            except ValueError:
                continue
    if ratchet_issues:
        return ToolResult(
            ok=False, error_code="TEST_THEATER_DETECTED", data=ratchet_issues
        )
    return ToolResult(ok=True, data={"checked": len(changed_files)})


def cmd_verify(repo_root: str, hq_root: str) -> ToolResult:
    frz = check_frozen_and_ratchet(repo_root)
    if not frz.ok:
        return frz

    if os.path.abspath(repo_root) == os.path.abspath(hq_root):
        try:
            r = subprocess.run(
                ["python3", os.path.join(hq_root, "scripts/validate-hq.py")],
                check=False,
                text=True,
                capture_output=True,
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            return ToolResult(
                ok=False, error_code="VERIFY_TIMEOUT", data="validate-hq.py timed out"
            )
        out, trunc = truncate_head_tail(r.stdout + r.stderr)
        return ToolResult(
            ok=r.returncode == 0,
            data=out,
            error_code=None if r.returncode == 0 else "VERIFY_FAILED",
            truncated=trunc,
        )

    outputs = []
    skip_dirs = {
        ".git",
        ".worktrees",
        ".synap",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
    }
    has_py_tests = False
    for _, dirs, files in os.walk(repo_root):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        if any(
            (fn.startswith("test_") and fn.endswith(".py")) or fn.endswith("_test.py")
            for fn in files
        ):
            has_py_tests = True
            break

    py_test_cmd = None
    if (
        os.path.exists(os.path.join(repo_root, "pyproject.toml"))
        or os.path.exists(os.path.join(repo_root, "pytest.ini"))
        or has_py_tests
    ):
        import shutil

        if shutil.which("pytest"):
            py_test_cmd = ["pytest", "-q", "-p", "no:cacheprovider"]
        else:
            py_test_cmd = [
                "python3",
                "-B",
                "-m",
                "unittest",
                "discover",
                "-s",
                ".",
                "-p",
                "test_*.py",
            ]

    has_npm_test = False
    pkg_json = os.path.join(repo_root, "package.json")
    if os.path.isfile(pkg_json):
        try:
            with open(pkg_json, encoding="utf-8") as pf:
                has_npm_test = bool((json.load(pf).get("scripts") or {}).get("test"))
        except (OSError, json.JSONDecodeError):
            has_npm_test = False

    checks = []
    if py_test_cmd:
        checks.append((True, py_test_cmd))
    checks.extend(
        [
            (has_npm_test, ["npm", "test"]),
            (
                os.path.exists(os.path.join(repo_root, "go.mod")),
                ["go", "test", "./..."],
            ),
            (os.path.exists(os.path.join(repo_root, "Cargo.toml")), ["cargo", "test"]),
            (
                os.path.exists(os.path.join(repo_root, "Package.swift")),
                ["swift", "test"],
            ),
        ]
    )
    for cond, cmd in checks:
        if cond:
            try:
                r = subprocess.run(
                    cmd,
                    cwd=repo_root,
                    check=False,
                    text=True,
                    capture_output=True,
                    timeout=120,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                return ToolResult(
                    ok=False,
                    error_code="RUNNER_ERROR",
                    data=f"{' '.join(cmd)} error: {exc}",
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
            if r.returncode != 0 and not (
                cmd[0] == "pytest" and r.returncode == 5 and not has_py_tests
            ):
                return ToolResult(
                    ok=False, error_code="TESTS_FAILED", data=outputs, truncated=trunc
                )
    return ToolResult(
        ok=True,
        data=outputs or "No project test runner detected; frozen checks passed.",
    )
