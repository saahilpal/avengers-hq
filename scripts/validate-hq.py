#!/usr/bin/env python3
"""Deterministic validator and end-to-end smoke test for Avengers HQ."""

import glob
import os
import subprocess
import sys
import tempfile

HQ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REQUIRED_FILES = [
    "AGENTS.md",
    "README.md",
    "install.sh",
    "bin/avengers",
    "adapters/AGENTS.md",
    "adapters/CLAUDE.md",
    "adapters/GEMINI.md",
    "adapters/cursor-avengers.mdc",
    ".team/constitution.md",
    ".team/org-chart.md",
    ".team/board.md",
    ".team/meeting.md",
    ".team/log.md",
    ".team/performance.md",
    ".team/book/INDEX.md",
    ".team/book/global-assets.md",
    ".team/book/harness-synthesis.md",
    "hooks/session-start.sh",
    "hooks/stop.sh",
    "hooks/pre-tool-use.sh",
    "hooks/gemini-hook.sh",
    "scripts/weekly-refresh.sh",
    "scripts/install-weekly-cron.sh",
    "scripts/jarvis-lite.py",
    "scripts/hq-cli.py",
    ".agents/archive/skills/coala-memory-ops/SKILL.md",
    ".agents/archive/skills/continuous-learning/SKILL.md",
    ".agents/archive/skills/postmortem-retrospective/SKILL.md",
    ".agents/assurance/skills/assurance-veto-gate/SKILL.md",
    ".agents/assurance/skills/code-review-checklist/SKILL.md",
    ".agents/assurance/skills/core-web-vitals-perf/SKILL.md",
    ".agents/assurance/skills/eval-mutation-testing/SKILL.md",
    ".agents/assurance/skills/llm-evals-structured-io/SKILL.md",
    ".agents/assurance/skills/verification-before-claim/SKILL.md",
    ".agents/chaos/skills/adversarial-redteam/SKILL.md",
    ".agents/chaos/skills/auth-identity-rbac/SKILL.md",
    ".agents/chaos/skills/prompt-injection-defense/SKILL.md",
    ".agents/design/skills/browser-qa-verify/SKILL.md",
    ".agents/design/skills/frontend-react-next/SKILL.md",
    ".agents/design/skills/motion-scroll-animations/SKILL.md",
    ".agents/design/skills/react-nextjs-performance/SKILL.md",
    ".agents/design/skills/tailwind-v4-modern-css/SKILL.md",
    ".agents/design/skills/ui-craft-a11y/SKILL.md",
    ".agents/forge/skills/api-design-contracts/SKILL.md",
    ".agents/forge/skills/async-queues-caching/SKILL.md",
    ".agents/forge/skills/docker-ci-ops/SKILL.md",
    ".agents/forge/skills/go-rust-craft/SKILL.md",
    ".agents/forge/skills/mcp-tool-authoring/SKILL.md",
    ".agents/forge/skills/observability-incident/SKILL.md",
    ".agents/forge/skills/performance-profiling/SKILL.md",
    ".agents/forge/skills/python-craft/SKILL.md",
    ".agents/forge/skills/sql-database-craft/SKILL.md",
    ".agents/forge/skills/systematic-debugging/SKILL.md",
    ".agents/forge/skills/tdd-build/SKILL.md",
    ".agents/forge/skills/typescript-node-craft/SKILL.md",
    ".agents/leadership/skills/cap-command/SKILL.md",
    ".agents/leadership/skills/context-hygiene/SKILL.md",
    ".agents/leadership/skills/creative-brainstorming/SKILL.md",
    ".agents/leadership/skills/first-principles-thinking/SKILL.md",
    ".agents/leadership/skills/parallel-worktree-swarm/SKILL.md",
    ".agents/leadership/skills/planning-with-files/SKILL.md",
    ".agents/product/skills/frozen-prd-spec/SKILL.md",
    ".agents/product/skills/risk-threat-prioritization/SKILL.md",
    ".agents/research/skills/agentic-rag-graph/SKILL.md",
    ".agents/research/skills/primary-source-recon/SKILL.md",
    ".agents/research/skills/rag-hybrid-rerank/SKILL.md",
]

EXECUTABLE_SCRIPTS = [
    "bin/avengers",
    "install.sh",
    "hooks/session-start.sh",
    "hooks/stop.sh",
    "hooks/pre-tool-use.sh",
    "hooks/gemini-hook.sh",
    "scripts/weekly-refresh.sh",
    "scripts/install-weekly-cron.sh",
    "scripts/jarvis-lite.py",
    "scripts/hq-cli.py",
]

EXPECTED_ROLES = [
    ".agents/archive/ROLE.md",
    ".agents/assurance/ROLE.md",
    ".agents/chaos/ROLE.md",
    ".agents/design/ROLE.md",
    ".agents/forge/ROLE.md",
    ".agents/interns/ROLE.md",
    ".agents/leadership/ROLE.md",
    ".agents/product/ROLE.md",
    ".agents/research/ROLE.md",
    ".agents/specialists/ROLE.md",
]

EXPECTED_AGENTS = [
    ".agents/leadership/agents/cap.md",
    ".agents/research/agents/spiderman.md",
    ".agents/research/agents/strange.md",
    ".agents/product/agents/fury.md",
    ".agents/design/agents/shuri.md",
    ".agents/design/agents/wanda.md",
    ".agents/forge/agents/stark.md",
    ".agents/forge/agents/thor.md",
    ".agents/chaos/agents/loki.md",
    ".agents/chaos/agents/widow.md",
    ".agents/chaos/agents/punisher.md",
    ".agents/chaos/agents/hulk.md",
    ".agents/archive/agents/vision.md",
    ".agents/archive/agents/xavier.md",
    ".agents/archive/agents/wong.md",
    ".agents/assurance/agents/daredevil.md",
    ".agents/assurance/agents/hawkeye.md",
    ".agents/assurance/agents/panther.md",
    ".agents/specialists/agents/avengers-reserve-template.md",
]

STALE_BRAND_CHECK_FILES = [
    "adapters/AGENTS.md",
    "adapters/CLAUDE.md",
    "adapters/GEMINI.md",
    "adapters/cursor-avengers.mdc",
    "scripts/weekly-refresh.sh",
    "scripts/install-weekly-cron.sh",
    ".team/board.md",
    ".team/meeting.md",
    ".team/performance.md",
    ".team/constitution.md",
    ".team/org-chart.md",
]


def run(cmd, cwd=None, input_text=None):
    return subprocess.run(
        cmd, check=False, cwd=cwd, input=input_text, text=True, capture_output=True
    )


def check_e2e_cli(errors: list[str]) -> None:
    avengers_bin = os.path.join(HQ, "bin/avengers")
    res_hq = run([avengers_bin], cwd=HQ)
    if res_hq.returncode != 0:
        errors.append(
            f"bin/avengers (no-arg in HQ) failed ({res_hq.returncode}): {res_hq.stderr.strip()}"
        )

    with tempfile.TemporaryDirectory(prefix="avengers-e2e-") as tmp:
        if run(["git", "init"], cwd=tmp).returncode != 0:
            errors.append("git init failed in temp dir")
            return
        run(["git", "config", "user.email", "test@example.com"], cwd=tmp)
        run(["git", "config", "user.name", "Test"], cwd=tmp)
        claude_path = os.path.join(tmp, "CLAUDE.md")
        with open(claude_path, "w", encoding="utf-8") as f:
            f.write("# Existing User Rules\nKeep my rule.\n")
        run(["git", "add", "CLAUDE.md"], cwd=tmp)
        run(["git", "commit", "-m", "init"], cwd=tmp)

        res = run([avengers_bin, "assemble"], cwd=tmp)
        if res.returncode != 0:
            errors.append(f"avengers assemble failed: {res.stderr.strip()}")
            return

        # Re-run assemble to verify idempotency/upgrade
        res2 = run([avengers_bin, "assemble"], cwd=tmp)
        if res2.returncode != 0:
            errors.append(f"avengers assemble (2nd run) failed: {res2.stderr.strip()}")

        with open(claude_path, encoding="utf-8") as f:
            claude_txt = f.read()
        if (
            "Keep my rule." not in claude_txt
            or "<!-- AVENGERS-HQ:START -->" not in claude_txt
        ):
            errors.append(
                "CLAUDE.md did not preserve user rule and inject Avengers HQ block"
            )

        status_porcelain = run(["git", "status", "--porcelain"], cwd=tmp).stdout.strip()
        if status_porcelain != "M CLAUDE.md":
            errors.append(
                f"Unexpected git pollution in temp repo: {status_porcelain!r}"
            )

        for rel_req in [
            ".hq/board.md",
            ".hq/meeting.md",
            ".hq/log.md",
            ".hq/constitution.md",
            ".claude/settings.local.json",
            ".gemini/settings.json",
            ".claude/agents/cap.md",
            ".claude/agents/fury.md",
            ".claude/agents/stark.md",
            ".claude/agents/hulk.md",
            ".claude/agents/xavier.md",
            ".claude/commands/intake.md",
            ".claude/commands/review.md",
            ".agents/skills/cap-command/SKILL.md",
            ".agents/skills/tdd-build/SKILL.md",
            ".agents/skills/assurance-veto-gate/SKILL.md",
            ".agents/skills/python-craft/SKILL.md",
            ".agents/skills/frontend-react-next/SKILL.md",
        ]:
            if not os.path.exists(os.path.join(tmp, rel_req)):
                errors.append(f"{rel_req} was not created by avengers assemble")

        for board_cmd in [
            [
                avengers_bin,
                "board",
                "add",
                "T-1",
                "Thor",
                "Tier 2",
                "Build test",
                "Tests pass",
            ],
            [avengers_bin, "board", "done", "T-1", "Verified"],
        ]:
            r_b = run(board_cmd, cwd=tmp)
            if r_b.returncode != 0:
                errors.append(f"{' '.join(board_cmd[1:])} failed: {r_b.stderr.strip()}")

        for subcmd in ["status", "boot", "doctor", "map", "verify", "detach"]:
            r = run([avengers_bin, subcmd], cwd=tmp)
            if r.returncode != 0:
                errors.append(f"avengers {subcmd} failed: {r.stderr.strip()}")

        with open(claude_path, encoding="utf-8") as f:
            after_detach = f.read()
        if (
            "Keep my rule." not in after_detach
            or "<!-- AVENGERS-HQ:START -->" in after_detach
        ):
            errors.append(
                "avengers detach failed to cleanly strip Avengers block while preserving user CLAUDE.md"
            )


def main() -> int:
    errors = []
    for rel in REQUIRED_FILES + EXPECTED_ROLES:
        if not os.path.exists(os.path.join(HQ, rel)):
            errors.append(f"Missing required file: {rel}")

    for rel in EXECUTABLE_SCRIPTS:
        path = os.path.join(HQ, rel)
        if os.path.exists(path):
            if not os.access(path, os.X_OK):
                errors.append(f"Not executable: {rel}")
            if rel.endswith(".py"):
                r = run(
                    [
                        sys.executable,
                        "-B",
                        "-c",
                        f"import ast, pathlib; ast.parse(pathlib.Path({path!r}).read_text(encoding='utf-8'))",
                    ]
                )
            else:
                r = run(["bash", "-n", path])
            if r.returncode != 0:
                errors.append(f"syntax check failed for {rel}: {r.stderr.strip()}")

    for rel in [
        "adapters/AGENTS.md",
        "adapters/CLAUDE.md",
        "adapters/GEMINI.md",
        "adapters/cursor-avengers.mdc",
    ]:
        path = os.path.join(HQ, rel)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                txt = f.read()
            if "<!-- AVENGERS-HQ:START -->" not in txt or (
                "Captain America" not in txt and "Nick Fury" not in txt
            ):
                errors.append(
                    f"{rel}: missing AVENGERS-HQ marker or Nick Fury enforcement"
                )

    for rel in STALE_BRAND_CHECK_FILES:
        path = os.path.join(HQ, rel)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                if "marvels" in f.read().lower():
                    errors.append(f"{rel}: contains stale 'marvels' reference")

    agents = sorted(glob.glob(os.path.join(HQ, ".agents/*/agents/*.md")))
    rel_agents = [os.path.relpath(a, HQ) for a in agents]
    if sorted(EXPECTED_AGENTS) != rel_agents:
        errors.append(
            f"Agent roster mismatch.\nExpected: {sorted(EXPECTED_AGENTS)}\nFound:    {rel_agents}"
        )

    for rel in rel_agents:
        path = os.path.join(HQ, rel)
        with open(path, encoding="utf-8") as f:
            txt = f.read()
        for sec in (
            "## When to Use",
            "## When Not to Use",
            "## Steps",
            "## Common Mistakes",
            "## How to Check",
            "## Example",
        ):
            if sec not in txt:
                errors.append(f"{rel}: missing '{sec}'")
        if "None live yet" in txt:
            errors.append(
                f"{rel}: still says 'None live yet' instead of live department weapon"
            )

    pre_hook = os.path.join(HQ, "hooks/pre-tool-use.sh")
    r_block = run(
        [pre_hook],
        input_text='{"tool_input":{"command":"git push --force origin main"}}',
    )
    if r_block.returncode != 2:
        errors.append(
            f"pre-tool-use.sh should exit 2 on force-push, got {r_block.returncode}"
        )
    r_allow = run([pre_hook], input_text='{"tool_input":{"command":"git status"}}')
    if r_allow.returncode != 0:
        errors.append(
            f"pre-tool-use.sh should exit 0 on safe command, got {r_allow.returncode}"
        )

    gem_hook = os.path.join(HQ, "hooks/gemini-hook.sh")
    r_gem = run([gem_hook, "SessionStart"], input_text="{}")
    if r_gem.returncode != 0 or not r_gem.stdout.strip().startswith("{"):
        errors.append(
            f"gemini-hook.sh SessionStart did not output valid JSON: {r_gem.stdout!r}"
        )
    r_gem_block = run(
        [gem_hook, "BeforeTool"],
        input_text='{"tool_input":{"command":"git push --force"}}',
    )
    if r_gem_block.returncode != 2:
        errors.append(
            f"gemini-hook.sh BeforeTool should exit 2 on force-push, got {r_gem_block.returncode}"
        )

    with open(os.path.join(HQ, "AGENTS.md"), encoding="utf-8") as f:
        lines = len(f.read().splitlines())
    if lines >= 150:
        errors.append(f"AGENTS.md exceeds 150 lines ({lines})")

    check_e2e_cli(errors)

    if errors:
        print("VALIDATION FAILED:")
        for e in errors:
            print(f" - {e}")
        return 1

    print(
        f"VALIDATION PASSED: {len(rel_agents)} agent files, {len(REQUIRED_FILES)} core files, "
        f"{len(EXECUTABLE_SCRIPTS)} shell scripts, e2e CLI test passed, AGENTS.md={lines} lines."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
