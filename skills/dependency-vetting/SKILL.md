---
name: dependency-vetting
description: Verify package name, publisher, version pin, and compatible license.
---

# dependency-vetting

## When to Use
Before installing any new dependency.

## When Not to Use
Stdlib-only tasks.

## Steps
1. Read target state/files before acting.
2. Run: `python3 -m pip index versions <pkg>`
3. Verify output before reporting.

## Typical AI Mistakes
- Installing unpinned or hallucinated package names.

## Check
Exact pinned version and license recorded.
