---
name: requirements
description: Restate vague requests as word-for-word constraints and runnable done checks.
---

# requirements

## When to Use
Ambiguous or user-facing requests.

## When Not to Use
Exact single-file bugfix with clear test.

## Steps
1. Read target state/files before acting.
2. Run: `bin/frank freeze-tests tests/test_app.py`
3. Verify output before reporting.

## Typical AI Mistakes
- Guessing requirements instead of locking done checks.

## Check
Constraint ledger and done checks recorded.
