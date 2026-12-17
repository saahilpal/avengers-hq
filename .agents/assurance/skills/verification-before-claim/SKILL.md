---
name: verification-before-claim
description: Run the exact verification command fresh after the final edit and cite raw output before claiming any pass.
---

# verification-before-claim

## When to Use
Before marking any task done, opening a PR, or reporting results to the boss.

## When Not to Use
Never skip this skill.

## Steps
1. **Re-run lint, unit tests, and `avengers verify` *after* the last edit.** *Why:* Prior runs are invalidated by any edit.
2. **Check exit code `0`, test count > 0, and absence of skips/test-theater.** *Why:* Catches silent `ran 0 tests` passes.
3. **Mark anything not run as `unknown`—never extrapolate.** *Why:* Zero hallucinated pass claims.

## Common Mistakes
Saying 'should pass' or 'tests passed earlier' after making a quick tweak.

## How to Check
Fresh command output in current turn shows `exit 0` and real assertions.

## Example
Run `ruff check . && python3 scripts/validate-hq.py && python3 scripts/test-hq-v2.py` after final commit.
