#!/usr/bin/env python3
"""Deterministic CLI backend for Avengers HQ v2."""

import json
import os
import shutil
import subprocess
import sys

HQ_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from avengers_core.board_cas import board_op, inbox_op
from avengers_core.contracts import resolve_state_dir
from avengers_core.deslop import run_deslop
from avengers_core.evolve import run_evolve
from avengers_core.llm_wire import wire_provider
from avengers_core.mcp_router import mcp_op
from avengers_core.meetings import run_meeting
from avengers_core.memory_coala import memory_op
from avengers_core.mission import run_mission
from avengers_core.research_crawl import crawl_and_cite
from avengers_core.security_verify import cmd_audit, cmd_verify, freeze_tests
from avengers_core.skills_mgr import skill_op
from avengers_core.swarm import (
    build_harness_cmd,
    merge_worker,
    reap_workers,
    spawn_worker,
    tier3_gate,
)

CLAUDE_HEROES = [
    (
        "nick-fury",
        "Nick Fury (Leadership): CEO, Chief Strategist, and sole human interface orchestrating the Avengers.",
        "Read, Grep, Glob, Bash",
        "sonnet",
        ".agents/leadership/agents/fury.md",
    ),
    (
        "iron-man",
        "Iron Man (Forge): Chief Architect for system design, context pipelines, synap AST mapping, and Jarvis-Lite routing.",
        "Read, Grep, Glob, Bash",
        "sonnet",
        ".agents/forge/agents/stark.md",
    ),
    (
        "thor",
        "Thor (Forge): Lead Builder for clean implementation, TDD tests, performance tuning, and release prep.",
        "Read, Edit, Write, Grep, Glob, Bash",
        "sonnet",
        ".agents/forge/agents/thor.md",
    ),
    (
        "loki",
        "Loki (Chaos): Edge-case breaker for race conditions, weird inputs, and failure-mode hunting before coding.",
        "Read, Grep, Glob",
        "sonnet",
        ".agents/chaos/agents/loki.md",
    ),
    (
        "black-widow",
        "Black Widow (Chaos): Security and privacy guardian for auth boundaries, secrets, and untrusted-input quarantine.",
        "Read, Grep, Glob, Bash",
        "sonnet",
        ".agents/chaos/agents/widow.md",
    ),
    (
        "punisher",
        "Punisher (Chaos): Red-team gap hunter for CI/CD, APIs, hooks, and workflow loopholes.",
        "Read, Grep, Glob, Bash",
        "sonnet",
        ".agents/chaos/agents/punisher.md",
    ),
    (
        "daredevil",
        "Daredevil (Assurance): Truth veto auditor verifying every file path, symbol, and claim against raw tool output.",
        "Read, Grep, Glob, Bash",
        "sonnet",
        ".agents/assurance/agents/daredevil.md",
    ),
    (
        "hawkeye",
        "Hawkeye (Assurance): Eval and test veto auditor verifying real test runs, coverage, and pass@k reliability.",
        "Read, Grep, Glob, Bash",
        "sonnet",
        ".agents/assurance/agents/hawkeye.md",
    ),
    (
        "black-panther",
        "Black Panther (Assurance): Security and release veto auditor blocking unsafe permissions or unverified releases.",
        "Read, Grep, Glob, Bash",
        "sonnet",
        ".agents/assurance/agents/panther.md",
    ),
    (
        "spider-man",
        "Spider-Man (Research): Tech and OSS trend scout for libraries, docs, and community patterns.",
        "Read, Grep, Glob, WebSearch, WebFetch",
        "haiku",
        ".agents/research/agents/spiderman.md",
    ),
    (
        "doctor-strange",
        "Doctor Strange (Research): Primary-source fact-checker verifying claims against official docs and release notes.",
        "Read, Grep, Glob, WebSearch, WebFetch",
        "sonnet",
        ".agents/research/agents/strange.md",
    ),
    (
        "captain-america",
        "Captain America (Product): Product lead turning short requests into clear specs and frozen acceptance criteria.",
        "Read, Grep, Glob",
        "sonnet",
        ".agents/product/agents/cap.md",
    ),
    (
        "shuri",
        "Shuri (Design): UX architect mapping user flows, edge states, and interaction clarity.",
        "Read, Grep, Glob",
        "sonnet",
        ".agents/design/agents/shuri.md",
    ),
    (
        "scarlet-witch",
        "Scarlet Witch (Design): Design systems and accessibility specialist for visual consistency and a11y.",
        "Read, Grep, Glob",
        "sonnet",
        ".agents/design/agents/wanda.md",
    ),
    (
        "hulk",
        "Hulk (Chaos): Human-only emergency specialist and Red-Green Smash TDD enforcer.",
        "Read, Edit, Write, Grep, Glob, Bash",
        "sonnet",
        ".agents/chaos/agents/hulk.md",
    ),
    (
        "vision",
        "Vision (Archive): Audit, decision log, scorecard, and Mind Stone verification specialist.",
        "Read, Grep, Glob",
        "sonnet",
        ".agents/archive/agents/vision.md",
    ),
    (
        "professor-x",
        "Professor X (Archive): CoALA 3-layer memory curator and knowledge hygiene lead.",
        "Read, Grep, Glob",
        "sonnet",
        ".agents/archive/agents/xavier.md",
    ),
    (
        "wong",
        "Wong (Archive): Meeting room serializer, changelog, and operational runbook keeper.",
        "Read, Grep, Glob",
        "haiku",
        ".agents/archive/agents/wong.md",
    ),
]


def cmd_doctor(repo_root: str, hq_root: str) -> int:
    state_dir = resolve_state_dir(repo_root)
    state_label = ".hq" if state_dir.endswith(".hq") else ".team"
    print("=== Avengers HQ Capability Doctor ===")
    print(f"Repo: {repo_root}")
    print(f"HQ:   {hq_root}")
    tools = [
        "git",
        "python3",
        "synap",
        "ruff",
        "gh",
        "ollama",
        "agy",
        "codex",
        "claude",
        "gemini",
        "opencode",
        "aider",
    ]
    print("--- Local Capabilities ---")
    for t in tools:
        path = shutil.which(t)
        print(f"  {t:<8}: {path if path else 'not installed'}")

    print("--- Runtime Integration ---")
    checks = [
        (
            f"{state_label}/board.md",
            os.path.exists(os.path.join(state_dir, "board.md")),
        ),
        (
            f"{state_label}/constitution.md",
            os.path.exists(os.path.join(state_dir, "constitution.md")),
        ),
        (
            "Department weapons (.agents/skills)",
            os.path.exists(
                os.path.join(repo_root, ".agents/skills/avengers-orchestrator/SKILL.md")
            ),
        ),
        (
            "Claude Hero roster (.claude/agents)",
            os.path.isdir(os.path.join(repo_root, ".claude/agents")),
        ),
        (
            "Claude hooks (.claude/settings.local.json)",
            os.path.exists(os.path.join(repo_root, ".claude/settings.local.json")),
        ),
        (
            "Gemini hooks (.gemini/settings.json)",
            os.path.exists(os.path.join(repo_root, ".gemini/settings.json")),
        ),
        (
            "Unified hook (hooks/avengers-hook.py)",
            os.path.exists(os.path.join(hq_root, "hooks/avengers-hook.py")),
        ),
    ]
    for label, ok in checks:
        print(f"  {label:<44}: {'LIVE' if ok else 'missing'}")

    jarvis = subprocess.run(
        [sys.executable, os.path.join(hq_root, "scripts/jarvis-lite.py"), "--check"],
        check=False,
        text=True,
        capture_output=True,
    )
    print(f"--- Jarvis-Lite ---\n  {(jarvis.stdout or jarvis.stderr).strip()}")
    return 0


def cmd_export_claude_agents(repo_root: str, hq_root: str) -> int:
    out_dir = os.path.join(repo_root, ".claude/agents")
    os.makedirs(out_dir, exist_ok=True)
    count = 0
    for slug, desc, tools, model, rel_src in CLAUDE_HEROES:
        src = os.path.join(hq_root, rel_src)
        if not os.path.exists(src):
            continue
        dest = os.path.join(out_dir, f"{slug}.md")
        is_hq = os.path.isdir(os.path.join(repo_root, ".hq"))
        hero_ref = rel_src.replace(".agents/", ".hq/heroes/") if is_hq else rel_src
        const_ref = ".hq/constitution.md" if is_hq else ".team/constitution.md"
        inbox_ref = ".hq/inbox/" if is_hq else ".team/inbox/"
        content = (
            f"---\nname: {slug}\ndescription: {desc}\ntools: {tools}\nmodel: {model}\n---\n\n"
            f"You are a living Avenger. Read `{hero_ref}` and `{const_ref}` before acting.\n"
            f"Return a concise handoff (or stage in `{inbox_ref}`): `Status | Summary (<=5 lines) | Artifacts/Paths | Evidence/URLs | Open Risks/Unknowns`.\n"
        )
        with open(dest, "w", encoding="utf-8") as f:
            f.write(content)
        count += 1
    print(f"Exported {count} living Heroes to {out_dir}")
    return 0


def _print_res(res, exit_nonzero: bool = True) -> int:
    print(res.to_json())
    return 0 if (res.ok or not exit_nonzero) else 1


def main() -> int:
    if len(sys.argv) < 4:
        print("Usage: hq-cli.py <repo_root> <hq_root> <cmd> [args...]", file=sys.stderr)
        return 1
    repo_root, hq_root, cmd = sys.argv[1:4]
    rest = sys.argv[4:]

    if cmd == "doctor":
        return cmd_doctor(repo_root, hq_root)
    if cmd == "export-claude-agents":
        return cmd_export_claude_agents(repo_root, hq_root)
    if cmd == "wire":
        prov = rest[0] if rest else "auto"
        smoke = "--no-smoke" not in rest
        return _print_res(wire_provider(prov, smoke_test=smoke))
    if cmd == "board":
        exp = None
        clean_args = []
        i = 0
        while i < len(rest):
            if rest[i] == "--expected-hash" and i + 1 < len(rest):
                exp = rest[i + 1]
                i += 2
            else:
                clean_args.append(rest[i])
                i += 1
        sub = clean_args[0] if clean_args else "list"
        return _print_res(board_op(repo_root, sub, clean_args[1:], expected_hash=exp))
    if cmd == "inbox":
        sub = rest[0] if rest else "list"
        hero = rest[1] if len(rest) > 1 else "fury"
        msg = " ".join(rest[2:]) if len(rest) > 2 else ""
        return _print_res(inbox_op(repo_root, sub, hero, msg))
    if cmd == "spawn":
        if "--help" in rest or "-h" in rest or len(rest) < 2:
            print(
                "Usage: avengers spawn <task_id> <cmd_str|--contract <json>> [timeout_s]",
                file=sys.stderr,
            )
            return 0 if ("--help" in rest or "-h" in rest) else 1
        if rest[0] == "--harness" and len(rest) >= 4:
            harness, task_id, prompt = rest[1], rest[2], rest[3]
            return _print_res(
                spawn_worker(repo_root, task_id, build_harness_cmd(harness, prompt))
            )
        if "--contract" in rest:
            idx = rest.index("--contract")
            if idx + 1 >= len(rest):
                print("Error: --contract requires JSON string or path", file=sys.stderr)
                return 1
            raw_c = rest[idx + 1]
            if os.path.isfile(raw_c):
                with open(raw_c, encoding="utf-8") as cf:
                    c_dict = json.load(cf)
            else:
                c_dict = json.loads(raw_c)
            return _print_res(
                spawn_worker(
                    repo_root,
                    str(c_dict.get("task_id", "")),
                    str(c_dict.get("cmd", "")),
                    timeout_s=int((c_dict.get("limits") or {}).get("timeout_s", 120)),
                    assignment=c_dict,
                    require_contract=True,
                )
            )
        return _print_res(
            spawn_worker(repo_root, rest[0], rest[1], require_contract=True)
        )
    if cmd == "gate":
        if len(rest) < 2:
            print(
                "Usage: avengers gate <task_id> <impl_cmd> [checker_cmd]",
                file=sys.stderr,
            )
            return 1
        return _print_res(
            tier3_gate(
                repo_root, hq_root, rest[0], rest[1], rest[2] if len(rest) > 2 else None
            )
        )
    if cmd == "memory":
        sub = rest[0] if rest else "list"
        hero = rest[1] if len(rest) > 1 else "fury"
        content = rest[2] if len(rest) > 2 else ""
        target_file = rest[3] if len(rest) > 3 else ""
        return _print_res(
            memory_op(repo_root, sub, hero, content, target_file=target_file)
        )
    if cmd == "merge":
        if not rest:
            print("Usage: avengers merge <task_id>", file=sys.stderr)
            return 1
        return _print_res(merge_worker(repo_root, rest[0]))
    if cmd == "reap":
        return _print_res(reap_workers(repo_root))
    if cmd == "skill":
        sub = rest[0] if rest else "list"
        name = rest[1] if len(rest) > 1 else None
        return _print_res(skill_op(repo_root, hq_root, sub, name))
    if cmd == "audit":
        return _print_res(cmd_audit(repo_root))
    if cmd == "de-slop":
        return _print_res(run_deslop(repo_root))
    if cmd == "evolve":
        dry = "--live" not in rest
        return _print_res(run_evolve(repo_root, hq_root, dry_run=dry))
    if cmd == "run":
        resume_id = None
        prompt_parts = []
        i = 0
        while i < len(rest):
            if rest[i] == "--resume" and i + 1 < len(rest):
                resume_id = rest[i + 1]
                i += 2
            else:
                prompt_parts.append(rest[i])
                i += 1
        prompt = " ".join(prompt_parts)
        if not prompt and not resume_id:
            print(
                'Usage: avengers run "<mission>" [--resume <mission_id>]',
                file=sys.stderr,
            )
            return 2
        res = run_mission(repo_root, hq_root, prompt, resume_id=resume_id)
        return _print_res(res)
    if cmd == "meeting":
        if len(rest) < 3:
            print(
                "Usage: avengers meeting <mission_id> <kickoff|debrief|conflict> <agenda> [participants_csv]",
                file=sys.stderr,
            )
            return 1
        parts = rest[3].split(",") if len(rest) > 3 else ["thor", "stark", "daredevil"]
        return _print_res(run_meeting(repo_root, rest[0], rest[1], rest[2], parts))
    if cmd == "mcp":
        sub = rest[0] if rest else "list"
        hero = "fury"
        if "--hero" in rest:
            hi = rest.index("--hero")
            if hi + 1 < len(rest):
                hero = rest[hi + 1]
        return _print_res(mcp_op(repo_root, sub, rest[1:], hero=hero))
    if cmd == "crawl":
        if not rest:
            print("Usage: avengers crawl <url> [hero]", file=sys.stderr)
            return 1
        return _print_res(
            crawl_and_cite(
                repo_root, rest[0], hero=rest[1] if len(rest) > 1 else "spiderman"
            )
        )
    if cmd == "freeze-tests":
        return _print_res(freeze_tests(repo_root, rest))
    if cmd == "verify":
        return _print_res(cmd_verify(repo_root, hq_root))

    print(f"Unknown subcommand: {cmd}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
