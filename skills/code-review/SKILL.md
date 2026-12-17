---
name: code-review
description: Fresh read-only reviewer inspects diff, runs software, and tries to break it.
---

# code-review

## When to Use
Every code change before merge.

## When Not to Use
Implementer reviewing own code.

## Steps
1. Read target state/files before acting.
2. Run: `git diff HEAD~1..HEAD && bin/frank verify`
3. Verify output before reporting.

## Typical AI Mistakes
- Rubber-stamping without running tests.

## Check
Signed receipt from non-builder reviewer.
