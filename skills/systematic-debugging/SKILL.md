---
name: systematic-debugging
description: Reproduce failure first, form causal hypothesis, fix root cause.
---

# systematic-debugging

## When to Use
Any test failure, exception, or unexpected behavior.

## When Not to Use
Greenfield feature with no bug.

## Steps
1. Read target state/files before acting.
2. Run: `python3 -B -m unittest -k <failing_test>`
3. Verify output before reporting.

## Typical AI Mistakes
- Guessing fixes or masking errors with fallbacks.

## Check
Minimal repro failed before fix and passed after.
