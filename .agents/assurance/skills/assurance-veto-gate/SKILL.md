---
name: assurance-veto-gate
description: Independent fresh-context review gate that runs tests, audit, and de-slop and vetoes broken or unverified merges.
---

# assurance-veto-gate

## When to Use
Before merging any worker branch or marking any mission `DONE`.

## When Not to Use
Never skip this gate.

## Steps
1. **Enforce `reviewer_hero != impl_hero` with zero implementer transcript.** *Why:* Prevents self-grading blindness.
2. **Run `avengers verify`, `avengers audit`, and `avengers de-slop` fresh after the last edit.** *Why:* Old test runs prove nothing.
3. **Write a SHA-bound receipt; send a `blocker` to the implementer on `VETO`.** *Why:* Blocks merging broken code.

## Common Mistakes
Trusting 'tests pass' without running them; reviewing your own code.

## How to Check
`.hq/reviews/<task_id>.json` has `"verdict": "APPROVE"` matching `HEAD` SHA.

## Example
`avengers gate T-1 "python3 ..."` -> Daredevil runs verify/audit/de-slop -> `APPROVE` or `VETO`.
