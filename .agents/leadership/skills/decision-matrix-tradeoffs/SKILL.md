---
name: decision-matrix-tradeoffs
description: Score technical options against weighted criteria, distinguishing reversible two-way doors from irreversible one-way doors.
---

# decision-matrix-tradeoffs

## When to Use
Choosing between libraries, data models, or architecture paths with real tradeoffs.

## When Not to Use
Trivial naming or formatting choices.

## Steps
1. **Classify the decision as 2-way door (reversible) or 1-way door (hard to reverse).** *Why:* Spend deep time only on 1-way doors.
2. **Score options on 3–5 concrete criteria (correctness, latency, complexity, cost).** *Why:* Makes tradeoffs explicit.
3. **Record the decision and revisit trigger in `.hq/log.md`.** *Why:* Prevents re-arguing settled choices.

## Common Mistakes
Treating every choice like a 1-way door; ignoring maintenance cost.

## How to Check
Decision log states chosen option, runner-up, and why.

## Example
Pick `crawl4ai` in an isolated optional venv over core `requirements.txt` to keep core 0-dep.
