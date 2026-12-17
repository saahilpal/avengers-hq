---
name: parallel-worktree-swarm
description: Run independent DAG nodes in parallel Git worktrees with disjoint owned_files globs and sequential review-gated merges.
---

# parallel-worktree-swarm

## When to Use
Medium or large missions with 2+ independent modules that can execute concurrently without file conflicts.

## When Not to Use
Tiny 1-file tasks or sequentially dependent changes touching the same file.

## Steps
1. Partition the mission DAG so parallel nodes have strictly disjoint `owned_files` globs.
2. Spawn each node in an isolated Git worktree via `avengers spawn` with full assignment contract.
3. Deliver Maildir inbox messages (`ask`, `blocker`, `handoff`) between turns; escalate blockers to `cap`.
4. Merge branches sequentially one at a time only after `run_independent_review` issues `APPROVE` on exact `HEAD` SHA.

## Common Mistakes
- Letting two parallel workers edit the same file (why: causes merge conflicts and wasted rework).

## How to Check
`git worktree list` cleans up after merge, zero merge conflicts, and every merged branch has an `APPROVE` receipt.

## Example
`thor` implements `api.py` in worktree A while `shuri` updates `ui.tsx` in worktree B; `daredevil` reviews each before sequential merge.
