---
name: continuous-learning
description: Extract recurring instincts, fixes, and workflow lessons from mission logs into CoALA memory and locked eval improvements (`avengers evolve`).
---

# continuous-learning

## When to Use
After completing any mission, debugging a recurring failure, or running `avengers evolve`.

## When Not to Use
During active implementation before `avengers verify` passes.

## Steps
1. Inspect `.hq/log.md` and `.hq/events.jsonl` for repeated errors, vetoes, or wasted turns.
2. Record root cause + rule (`What failed -> Root cause -> Rule`) via `avengers memory add <hero>`.
3. Propose one small harness/skill change and test against `evals/tasks.json` (`tuning` then `held_out`).
4. Keep the change only if tuning improves and held-out does not regress; otherwise revert immediately.

## Common Mistakes
- Editing tests or held-out evals to force a pass (why: destroys signal and causes overfitting).

## How to Check
`avengers evolve` reports SHA-locked evals intact and zero held-out regressions.

## Example
After a worker wasted 3 turns reading files, pre-seed initial file snippets in `worker_exec.py` and confirm eval pass rate holds.
