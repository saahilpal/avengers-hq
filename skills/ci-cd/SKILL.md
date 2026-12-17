---
name: ci-cd
description: Ensure local verify/lint matches CI checks cleanly.
---

# ci-cd

## When to Use
Modifying workflows, hooks, or build scripts.

## When Not to Use
Purely local doc edits.

## Steps
1. Read target state/files before acting.
2. Run: `ruff check . && bin/frank doctor`
3. Verify output before reporting.

## Typical AI Mistakes
- Assuming local passing means CI matches without checking.

## Check
All local + hook canary checks pass.
