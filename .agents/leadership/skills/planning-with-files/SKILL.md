---
name: planning-with-files
description: Maintain persistent plan.md and todo.md checklists on disk with bounded verification loops for multi-hour or multi-file tasks. Do NOT use for 1-file fixes.
---

# planning-with-files

## When to Use
Long-horizon, multi-file engineering missions that may span compaction or crash-resumption.

## When Not to Use
Tiny single-file changes solvable in under 5 steps.

## Steps
1. Write concrete phases, owned files, and runnable done-checks into `.hq/board.md` / `plan.md` BEFORE editing.
2. Execute one atomic slice at a time in an isolated worktree and update state (`events.jsonl` / `todo.md`) after each step.
3. Run a bounded verification loop (`test -> inspect failure -> str_replace -> re-test`, max 3 attempts) before advancing.
4. Checkpoint in git so any failure rolls back cleanly without losing progress.

## Common Mistakes
- Keeping plans only in chat context (why: lost on compaction, causing goal drift and repeated work).

## How to Check
Verify `events.jsonl` and `.hq/board.md` reflect every completed slice and rollback checkpoints exist.

## Example
Large API + UI build locks 3 waves on `.hq/board.md`, checkpoints each wave SHA, and resumes cleanly after interruption.
