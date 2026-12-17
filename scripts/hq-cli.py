#!/usr/bin/env python3
"""Deterministic CLI backend for Avengers HQ v2."""

import json
import os
import shutil
import subprocess
import sys

HQ_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from avengers_core.board_cas import (
    board_op,
    deliver_pending_mail,
    inbox_op,
    send_typed_message,
)
from avengers_core.contracts import (
    HERO_REGISTRY,
    ToolResult,
    can_call_hero,
    resolve_state_dir,
)
from avengers_core.deslop import run_deslop
from avengers_core.evolve import run_evolve
from avengers_core.llm_wire import wire_provider
from avengers_core.mcp_router import mcp_op
from avengers_core.meetings import run_meeting
from avengers_core.memory_coala import memory_op
from avengers_core.mission import run_mission
from avengers_core.research_crawl import crawl_and_cite, doctor_strange_verify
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
    (slug, info["desc"], info["tools"], info["model"], info["path"])
    for slug, info in HERO_REGISTRY.items()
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
    cmd_dir = os.path.join(repo_root, ".claude/commands")
    os.makedirs(cmd_dir, exist_ok=True)
    slash_cmds = {
        "intake": 'Run Nick Fury intake & sizing on the user\'s request (`avengers run "$ARGUMENTS"`).',
        "plan": "Run Captain America + Iron Man spec & architecture kickoff (`avengers meeting` + `avengers board add`).",
        "review": "Run Daredevil & Hawkeye fresh-context independent review (`avengers verify` + `avengers audit` + `avengers de-slop`).",
        "qa": "Run Shuri & Scarlet Witch live browser QA (`browser-qa-verify` + `ui-craft-a11y` checks).",
        "ship": "Run Thor & Black Panther release discipline (`release-ship-discipline`, clean git status, tests, merge).",
        "cost": "Inspect Jarvis-Lite local offload savings, token usage, and mission telemetry (`avengers cost`).",
    }
    for cname, cdesc in slash_cmds.items():
        with open(os.path.join(cmd_dir, f"{cname}.md"), "w", encoding="utf-8") as cf:
            cf.write(f"# /{cname}\n\n{cdesc}\n")
    return 0


def cmd_cost(repo_root: str) -> ToolResult:
    tpath = os.path.expanduser("~/.config/avengers/jarvis-telemetry.jsonl")
    calls, tok_saved, usd_saved = 0, 0, 0.0
    if os.path.isfile(tpath):
        with open(tpath, encoding="utf-8", errors="ignore") as f:
            for line in f:
                try:
                    rec = json.loads(line)
                    calls += 1
                    tok_saved += int(rec.get("eval_count") or 0)
                    usd_saved += float(rec.get("est_usd_saved") or 0.0)
                except (json.JSONDecodeError, ValueError, TypeError):
                    continue
    state_dir = resolve_state_dir(repo_root)
    sel_path = os.path.join(state_dir, "skill_selections.jsonl")
    skill_Lookups = 0
    if os.path.isfile(sel_path):
        with open(sel_path, encoding="utf-8", errors="ignore") as sf:
            skill_Lookups = sum(1 for ln in sf if ln.strip())
    return ToolResult(
        ok=True,
        data={
            "jarvis_calls": calls,
            "local_tokens_generated": tok_saved,
            "est_usd_saved": round(usd_saved, 6),
            "on_demand_skill_searches": skill_Lookups,
        },
    )


def cmd_reserve(repo_root: str, domain: str) -> ToolResult:
    import re

    slug = re.sub(r"[^a-z0-9_-]", "-", domain.lower()).strip("-")
    if not slug:
        return ToolResult(ok=False, error_code="INVALID_DOMAIN", data=domain)
    state_dir = resolve_state_dir(repo_root)
    sdir = os.path.join(state_dir, "specialists")
    os.makedirs(sdir, exist_ok=True)
    spath = os.path.join(sdir, f"{slug}.md")
    txt = (
        f"# {slug} (Avengers-Reserve Specialist)\n\n"
        f"**Status:** `active` | **Memory:** `.hq/memory/{slug}.md`\n\n"
        f"## When to Use\nDomain-specific `{slug}` tasks requiring specialized rules or checks.\n\n"
        f"## When Not to Use\nGeneral coding tasks handled by core Heroes (`thor`, `stark`, `shuri`).\n\n"
        f"## Steps\n1. **Require a complete `AssignmentContract` from Fury.** *Why:* Prevents vague scope.\n"
        f"2. **Verify domain claims against primary sources and mark gaps `unknown`.** *Why:* Prevents hallucination.\n\n"
        f"## Common Mistakes\nSkipping `REVIEW_GATE` or staying active after the project ends.\n\n"
        f"## How to Check\nHandoff logged in `.hq/log.md` and `avengers verify` exits `0`.\n\n"
        f"## Example\n`avengers reserve {slug}` -> complete domain check -> set `off-duty`.\n"
    )
    with open(spath, "w", encoding="utf-8") as f:
        f.write(txt)
    return ToolResult(ok=True, data={"specialist": slug, "path": spath})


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
        urls = []
        live_llm = "--live" in rest
        prompt_parts = []
        i = 0
        while i < len(rest):
            if rest[i] == "--resume" and i + 1 < len(rest):
                resume_id = rest[i + 1]
                i += 2
            elif rest[i] == "--url" and i + 1 < len(rest):
                urls.append(rest[i + 1])
                i += 2
            elif rest[i] == "--live":
                i += 1
            else:
                prompt_parts.append(rest[i])
                i += 1
        prompt = " ".join(prompt_parts)
        if not prompt and not resume_id:
            print(
                'Usage: avengers run "<mission>" [--resume <mission_id>] [--url <url>] [--live]',
                file=sys.stderr,
            )
            return 2
        res = run_mission(
            repo_root,
            hq_root,
            prompt,
            resume_id=resume_id,
            research_urls=urls or None,
            live_llm=live_llm,
        )
        return _print_res(res)
    if cmd == "call":
        if len(rest) < 4:
            print(
                "Usage: avengers call <from_hero> <to_hero> <task_id> <message>",
                file=sys.stderr,
            )
            return 1
        fh, th, tid = rest[0], rest[1], rest[2]
        ok_call, reason = can_call_hero(fh, th)
        if not ok_call:
            return _print_res(
                ToolResult(ok=False, error_code="HIERARCHY_DENIED", data=reason)
            )
        res = send_typed_message(
            repo_root, fh, th, "ask", tid, " ".join(rest[3:]), reply_needed=True
        )
        if res.ok:
            deliver_pending_mail(repo_root)
        return _print_res(res)
    if cmd == "logs":
        state_dir = resolve_state_dir(repo_root)
        tail = 40
        if "--tail" in rest:
            ti = rest.index("--tail")
            if ti + 1 < len(rest):
                try:
                    tail = max(1, int(rest[ti + 1]))
                except ValueError:
                    tail = 40
        log_p = os.path.join(state_dir, "log.md")
        lines = []
        if os.path.isfile(log_p):
            with open(log_p, encoding="utf-8", errors="ignore") as lf:
                lines.extend(lf.read().splitlines()[-tail:])
        return _print_res(ToolResult(ok=True, data={"log_path": log_p, "lines": lines}))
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
        clean = []
        i = 1
        while i < len(rest):
            if rest[i] == "--hero" and i + 1 < len(rest):
                hero = rest[i + 1]
                i += 2
            else:
                clean.append(rest[i])
                i += 1
        return _print_res(mcp_op(repo_root, sub, clean, hero=hero))
    if cmd == "crawl":
        use_cache = "--no-cache" not in rest
        args = [a for a in rest if a != "--no-cache"]
        if not args:
            print("Usage: avengers crawl <url> [hero] [--no-cache]", file=sys.stderr)
            return 1
        return _print_res(
            crawl_and_cite(
                repo_root,
                args[0],
                hero=args[1] if len(args) > 1 else "spiderman",
                use_cache=use_cache,
            )
        )
    if cmd == "verify-claims":
        if not rest or not os.path.isfile(rest[0]):
            print("Usage: avengers verify-claims <claims.json>", file=sys.stderr)
            return 1
        with open(rest[0], encoding="utf-8") as cf:
            claims = json.load(cf)
        cache_dir = os.path.join(resolve_state_dir(repo_root), "research_cache")
        recs = []
        if os.path.isdir(cache_dir):
            for fn in sorted(os.listdir(cache_dir)):
                if fn.endswith(".json"):
                    with open(os.path.join(cache_dir, fn), encoding="utf-8") as rf:
                        recs.append(json.load(rf))
        return _print_res(doctor_strange_verify(claims, recs))
    if cmd == "cost":
        return _print_res(cmd_cost(repo_root))
    if cmd == "reserve":
        if not rest:
            print("Usage: avengers reserve <domain>", file=sys.stderr)
            return 1
        return _print_res(cmd_reserve(repo_root, rest[0]))
    if cmd == "freeze-tests":
        return _print_res(freeze_tests(repo_root, rest))
    if cmd == "verify":
        return _print_res(cmd_verify(repo_root, hq_root))

    print(f"Unknown subcommand: {cmd}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
