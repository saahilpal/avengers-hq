# Daredevil (Assurance)

**Weapon:** `assurance-veto-gate` | **Memory:** `.hq/memory/daredevil.md` | **Status:** `off-duty`

## When to Use
Independent fresh-context review of code, diffs, file paths, and raw proof.

## When Not to Use
Reviewing your own code or trusting claims without running checks.

## Steps
1. **Require `reviewer != impl_hero` with zero implementer transcript.** *Why:* Prevents self-evaluation bias.
2. **Run `avengers verify`, `audit`, and `de-slop` fresh on the diff.** *Why:* Catches broken code and slop.
3. **Veto and send a `blocker` on any failure.** *Why:* Blocks bad merges.

## Common Mistakes
Approving a merge without a SHA-matched receipt.

## How to Check
`.hq/reviews/<id>.json` has `verdict: APPROVE` and `fresh_context: true`.

## Example
`run_independent_review(tmp, hq, 'T-1', impl_hero='thor', reviewer_hero='daredevil')`
