---
name: systematic-debugging
description: Hunt root causes with minimal repros, bisect, and trace logs before patching, stopping after 3 failed fixes.
---

# systematic-debugging

## When to Use
Any failing test, crash, race condition, or unexpected behavior where the root cause is not yet proven.

## When Not to Use
Adding a brand-new feature when existing tests pass.

## Steps
1. **Reproduce the failure deterministically with the smallest command.** *Why:* Guessing fixes without a repro wastes turns.
2. **Form one causal hypothesis and inspect the exact `file:line` and state.** *Why:* Random edits mask the real bug.
3. **Stop after 3 failed fixes on the same error and rethink the design.** *Why:* Three failures mean your mental model is wrong.

## Common Mistakes
Patching symptoms with `try/except` instead of fixing the broken invariant; changing multiple variables at once.

## How to Check
Repro fails before the fix and exits `0` after the fix with a regression test added.

## Example
`avengers run` failed with `ran 0 tests (rc=5)` -> inspected `test_math.py` -> switched to `unittest.TestCase` -> `11/11` passed.
