---
name: refactoring-legacy-code
description: Refactor messy legacy modules safely using characterization tests first, small strangler slices, and diff checks.
---

# refactoring-legacy-code

## When to Use
Cleaning up coupled, untested, or brittle existing modules.

## When Not to Use
Greenfield files or urgent production hotfixes.

## Steps
1. **Write characterization tests locking current behavior before changing structure.** *Why:* Ensures refactoring doesn't silently break callers.
2. **Extract one small pure helper at a time and re-run tests after each step.** *Why:* Keeps every step reversible.
3. **Delete dead code and duplicate paths once callers migrate.** *Why:* Prevents two-version rot.

## Common Mistakes
Rewriting a whole module from scratch without tests.

## How to Check
All characterization and unit tests pass with reduced complexity.

## Example
Add `test-hq-v2.py` regression tests before extracting `review_gate.py` from `swarm.py`.
