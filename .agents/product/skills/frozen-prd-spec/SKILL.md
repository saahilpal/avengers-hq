---
name: frozen-prd-spec
description: Turn messy requests into a short spec with frozen runnable acceptance criteria and explicit non-goals on board.md.
---

# frozen-prd-spec

## When to Use
Before coding any `medium` or `large` feature.

## When Not to Use
Tiny 1-function edits with obvious behavior.

## Steps
1. **List explicit `in_scope`, `non_goals`, and runnable `done_check` commands.** *Why:* Stops scope creep mid-build.
2. **Lock criteria on `.hq/board.md` via `avengers board add`.** *Why:* Gives Assurance an objective bar to test against.
3. **Freeze acceptance test hashes with `avengers freeze-tests`.** *Why:* Prevents workers from weakening tests to pass.

## Common Mistakes
Vague criteria like 'works well' instead of a runnable command.

## How to Check
`avengers board list` shows frozen acceptance criteria.

## Example
`avengers board add T-1 thor "Tier 2" "Add WAL mode" "pytest tests/test_db.py exits 0"`
