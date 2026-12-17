#!/usr/bin/env python3
"""Lean CLI dispatcher for the engineering team harness."""

import os
import sys

HQ_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HQ_ROOT, "scripts"))

from team_core.contracts import ToolResult
from team_core.doctor import run_doctor
from team_core.guards import (
    check_diff_and_ratchet,
    freeze_tests,
    run_audit,
    verify_code,
)
from team_core.orchestrator import run_job
from team_core.router import get_startup_index, select_skills
from team_core.state import record_lesson, search_lessons


def _emit(res: ToolResult) -> int:
    print(res.to_json())
    return 0 if res.ok else 1


def main() -> int:
    if len(sys.argv) < 4:
        print(
            "Usage: team_cli.py <repo_root> <hq_root> <cmd> [args...]", file=sys.stderr
        )
        return 1
    repo, hq, cmd, args = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    if cmd == "doctor":
        return _emit(run_doctor(repo, hq))
    if cmd == "audit":
        return _emit(run_audit(repo))
    if cmd == "verify":
        return _emit(verify_code(repo))
    if cmd == "ratchet":
        return _emit(
            check_diff_and_ratchet(repo, base_ref=args[0] if args else "HEAD~1")
        )
    if cmd == "freeze-tests":
        return _emit(freeze_tests(repo, args or ["test_app.py"]))
    if cmd == "skill":
        sub = args[0] if args else "index"
        if sub == "index":
            return _emit(ToolResult(ok=True, data=get_startup_index(hq)))
        if sub == "search":
            return _emit(
                ToolResult(ok=True, data=select_skills(repo, hq, " ".join(args[1:])))
            )
        if sub == "audit":
            idx = get_startup_index(hq)
            issues = []
            for s, d in idx.items():
                p = os.path.join(hq, "skills", s, "SKILL.md")
                with open(p, encoding="utf-8") as sf:
                    lines = sf.read().splitlines()
                if len(lines) > 100 or not d:
                    issues.append(f"{s}: lines={len(lines)}")
            return _emit(
                ToolResult(ok=not issues, data={"count": len(idx), "issues": issues})
            )
    if cmd == "lesson":
        sub = args[0] if args else "search"
        if sub == "add" and len(args) >= 3:
            record_lesson(repo, args[1], "manual", " ".join(args[2:]))
            return _emit(ToolResult(ok=True, data="recorded"))
        return _emit(ToolResult(ok=True, data=search_lessons(repo, " ".join(args[1:]))))
    if cmd == "run":
        prefer_llm = "--llm" in args
        clean = [a for a in args if a != "--llm"]
        if not clean:
            return _emit(
                ToolResult(
                    ok=False, error_code="INVALID_ARGS", next_action='team run "<job>"'
                )
            )
        return _emit(run_job(repo, hq, " ".join(clean), prefer_llm=prefer_llm))
    return _emit(ToolResult(ok=False, error_code="UNKNOWN_CMD", data=cmd))


if __name__ == "__main__":
    sys.exit(main())
