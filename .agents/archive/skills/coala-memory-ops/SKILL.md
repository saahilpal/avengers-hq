---
name: coala-memory-ops
description: Store, score, decay, and AST-prune 3-layer CoALA repo memory in SQLite and markdown.
---

# coala-memory-ops

## When to Use
Recording durable repo facts, failure lessons, or pruning stale memories.

## When Not to Use
Storing temporary scratch notes or secrets.

## Steps
1. **Tag each entry as `Semantic`, `Episodic`, or `Procedural` with `target_file`.** *Why:* Keeps memory searchable and tied to code.
2. **Run `avengers memory correct` when a rule fails; promote at >=2 corrections.** *Why:* Demotes bad habits and promotes recurring fixes.
3. **Run `avengers memory prune` after refactors to mark AST-changed files stale.** *Why:* Stops outdated advice from misleading Heroes.

## Common Mistakes
Saving secrets or unverified guesses into memory.

## How to Check
`avengers memory list <hero>` shows active entries and compiled `.hq/memory/<hero>.md` <200 lines.

## Example
`avengers memory add thor "Use unittest.TestCase in evals" scripts/run_eval_suite.py`
