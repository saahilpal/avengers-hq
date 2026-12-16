#!/usr/bin/env python3
"""Deterministic validator for Avengers HQ integrity."""
import glob
import os
import sys

HQ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REQUIRED_FILES = [
    "AGENTS.md",
    "README.md",
    "install.sh",
    "bin/avengers",
    ".team/constitution.md",
    ".team/org-chart.md",
    ".team/board.md",
    ".team/meeting.md",
    ".team/log.md",
    ".team/performance.md",
    ".team/book/INDEX.md",
    ".team/book/global-assets.md",
    "hooks/session-start.sh",
    "hooks/stop.sh",
]

EXPECTED_AGENTS = [
    ".agents/leadership/agents/fury.md",
    ".agents/research/agents/spiderman.md",
    ".agents/research/agents/strange.md",
    ".agents/product/agents/cap.md",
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


def main() -> int:
    errors = []
    for rel in REQUIRED_FILES:
        if not os.path.exists(os.path.join(HQ, rel)):
            errors.append(f"Missing required file: {rel}")

    agents = sorted(glob.glob(os.path.join(HQ, ".agents/*/agents/*.md")))
    rel_agents = [os.path.relpath(a, HQ) for a in agents]
    if sorted(EXPECTED_AGENTS) != rel_agents:
        errors.append(f"Agent roster mismatch.\nExpected: {sorted(EXPECTED_AGENTS)}\nFound:    {rel_agents}")

    for rel in rel_agents:
        path = os.path.join(HQ, rel)
        with open(path, encoding="utf-8") as f:
            txt = f.read()
        if "## My Persona" not in txt:
            errors.append(f"{rel}: missing '## My Persona'")
        if "## 15." not in txt and "15. Activation" not in txt:
            errors.append(f"{rel}: missing section 15")

    with open(os.path.join(HQ, "AGENTS.md"), encoding="utf-8") as f:
        lines = len(f.read().splitlines())
    if lines >= 150:
        errors.append(f"AGENTS.md exceeds 150 lines ({lines})")

    if errors:
        print("VALIDATION FAILED:")
        for e in errors:
            print(f" - {e}")
        return 1

    print(f"VALIDATION PASSED: {len(rel_agents)} agent files, {len(REQUIRED_FILES)} core files, AGENTS.md={lines} lines.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
