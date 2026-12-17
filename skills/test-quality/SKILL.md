---
name: test-quality
description: Verify tests have real assertions and fail when code is broken.
---

# test-quality

## When to Use
Writing or reviewing test files.

## When Not to Use
Non-code documentation edits.

## Steps
1. Read target state/files before acting.
2. Run: `bin/frank ratchet`
3. Verify output before reporting.

## Typical AI Mistakes
- Writing assert True, mocks only, or @unittest.skip.

## Check
Ratchet passes and mutation check fails the test.
