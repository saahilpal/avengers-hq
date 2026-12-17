---
name: eval-regression-gates
description: Run deterministic tuning and held-out eval suites with SHA-256 tamper locks, cost tracking, and regression blocking.
---

# eval-regression-gates

## When to Use
Measuring agent/skill quality, comparing before/after changes, or gating merges in CI.

## When Not to Use
Single-file unit tests with no prompt/harness evaluation.

## Steps
1. **Split tasks into `tuning` and `held_out` sets and lock eval files with SHA-256.** *Why:* Prevents overfitting and eval tampering.
2. **Measure pass rate, elapsed time, and estimated tokens side by side.** *Why:* Catch speed and cost regressions early.
3. **Revert automatically if any `held_out` task regresses.** *Why:* Tuning-only gains are often memorized.

## Common Mistakes
Editing held-out tests to make a change pass; running evals without comparing against baseline.

## How to Check
`python3 scripts/run_eval_suite.py /tmp/eval.json` shows `held_out_passed == held_out_total`.

## Example
Run `evals/tasks.json` before and after a router change and verify `0` regressions in `docs/EVAL_COMPARISON.md`.
