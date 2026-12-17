---
name: refactoring
description: Refactor only with passing characterization tests and small diffs.
---

# refactoring

## When to Use
Cleaning duplicate or complex existing code.

## When Not to Use
Unrequested rewrites of unrelated modules.

## Steps
1. Read target state/files before acting.
2. Run: `python3 -B -m unittest && git diff --stat`
3. Verify output before reporting.

## Typical AI Mistakes
- Changing behavior or breaking callers during cleanup.

## Check
Tests pass before and after with minimal diff.
