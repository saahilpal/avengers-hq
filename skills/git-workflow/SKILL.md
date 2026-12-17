---
name: git-workflow
description: Work on feature branches/worktrees; never force-push or skip hooks.
---

# git-workflow

## When to Use
Branching, committing, merging, or worktree cleanup.

## When Not to Use
Single read-only check.

## Steps
1. Read target state/files before acting.
2. Run: `git status && git branch --show-current`
3. Verify output before reporting.

## Typical AI Mistakes
- Using --no-verify, --force, or dirtying main.

## Check
Clean git status and verified branch commit.
