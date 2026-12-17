---
name: tdd-worktree
description: Write failing test first in an isolated git worktree, then minimal fix.
---

# tdd-worktree

## When to Use
Every production code change.

## When Not to Use
Read-only questions.

## Steps
1. Read target state/files before acting.
2. Run: `git worktree list && python3 -B -m unittest`
3. Verify output before reporting.

## Typical AI Mistakes
- Writing production code before a failing test.

## Check
Failing test observed first, then green in worktree.
