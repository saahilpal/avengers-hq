---
name: first-principles-thinking
description: Strip problems down to base physical/system constraints, verify every assumption, and rebuild without cargo-culting.
---

# first-principles-thinking

## When to Use
When existing workflows feel slow, bloated, or overly complex.

## When Not to Use
Routine maintenance where invariants are already clear.

## Steps
1. **List every assumption and mark each as verified fact or unverified habit.** *Why:* Exposed habits are where bloat hides.
2. **Reduce the problem to hard constraints (latency, memory, security, correctness).** *Why:* Separates real requirements from ceremony.
3. **Build the smallest mechanism that satisfies the hard constraints.** *Why:* Zero speculative abstraction.

## Common Mistakes
Copying patterns from large frameworks when 30 lines of stdlib solves it.

## How to Check
Every remaining component maps directly to a verified constraint.

## Example
Replace external repo-map binary with 15 lines of Python `ast` + `git ls-files`.
