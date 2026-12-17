---
name: docs-writing
description: Keep docs concise, accurate to observed code, with real commands.
---

# docs-writing

## When to Use
Updating README or architecture docs after behavior changes.

## When Not to Use
Unrequested doc bloat.

## Steps
1. Read target state/files before acting.
2. Run: `bin/frank doctor && wc -l README.md`
3. Verify output before reporting.

## Typical AI Mistakes
- Claiming unverified features or adding filler.

## Check
Every command in README verified runnable.
