---
name: verification-ratchet
description: Block deleted/weakened assertions and require fresh final-code receipt.
---

# verification-ratchet

## When to Use
Before claiming any task done.

## When Not to Use
Mid-edit draft exploration.

## Steps
1. Read target state/files before acting.
2. Run: `bin/frank verify && bin/frank ratchet`
3. Verify output before reporting.

## Typical AI Mistakes
- Citing stale test results from before the final edit.

## Check
Receipt commit_sha matches HEAD.
