---
name: debate
description: Run 2 independent researchers, 1 challenge round, and a fresh judge.
---

# debate

## When to Use
Hard-to-reverse architecture or unverified multi-option choices.

## When Not to Use
Routine tiny bugfixes.

## Steps
1. Read target state/files before acting.
2. Run: `python3 scripts/team_cli.py . . run "compare options"`
3. Verify output before reporting.

## Typical AI Mistakes
- Single agent confirming its own first assumption.

## Check
Two positions + challenge + judge decision recorded.
