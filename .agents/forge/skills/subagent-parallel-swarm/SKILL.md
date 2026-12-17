---
name: subagent-parallel-swarm
description: Run independent DAG nodes in parallel Git worktrees with disjoint owned_files, Maildir delivery, and serial merges.
---

# subagent-parallel-swarm

## When to Use
Large multi-file missions with 2+ independent workstreams.

## When Not to Use
Small sequential tasks where 1 Hero finishes faster alone.

## Steps
1. **Verify `depends_on` is acyclic and `owned_files` globs are disjoint across parallel nodes.** *Why:* Prevents merge conflicts.
2. **Run each node in an isolated `.worktrees/<id>` with stream loop breakers.** *Why:* Isolates failures and kills hung loops.
3. **Review each worktree before serial `merge_worker`.** *Why:* Never merge unverified code.

## Common Mistakes
Running parallel writers on the same file; merging without `REVIEW_GATE`.

## How to Check
Each wave merges cleanly with `require_review=True` and `0` conflicts.

## Example
`n2` (`stark`) and `n3` (`loki`) run in parallel wave -> reviewed -> serialized merge -> `n4` (`thor`).
