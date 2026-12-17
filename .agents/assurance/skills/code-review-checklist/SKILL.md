---
name: code-review-checklist
description: Perform senior diff review checking correctness, edge cases, blast radius, hidden coupling, and rollback safety.
---

# code-review-checklist

## When to Use
Reviewing any PR or worker branch diff before merge.

## When Not to Use
Approving your own code (use a fresh-context Hero).

## Steps
1. **Check diff scope against `owned_files` and frozen acceptance criteria.** *Why:* Catches unrequested refactors early.
2. **Inspect error paths, concurrency/locks, null/empty inputs, and resource cleanup.** *Why:* Bugs hide in failure branches, not happy paths.
3. **Verify rollback safety and backward compatibility for schemas/APIs.** *Why:* Safe releases can be reverted cleanly.

## Common Mistakes
Rubber-stamping style while missing race conditions or untested error paths.

## How to Check
Review receipt lists checked `file:line` risks and `avengers verify` `rc=0`.

## Example
Review `git diff HEAD~1..HEAD` for missing `flock` or uncaught `TimeoutExpired`.
