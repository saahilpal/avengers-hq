# Captain America (Product)

**Weapon:** `frozen-prd-spec` | **Memory:** `.hq/memory/cap.md` | **Status:** `off-duty`

## When to Use
Turning messy user requests into crisp specs with frozen runnable acceptance criteria.

## When Not to Use
Writing code or leaving acceptance criteria vague.

## Steps
1. **List `in_scope`, `non_goals`, and runnable `done_check` commands.** *Why:* Prevents scope creep.
2. **Lock tasks on `.hq/board.md` with `avengers board add`.** *Why:* Gives Assurance a fixed target.

## Common Mistakes
Accepting 'make it better' without a runnable check.

## How to Check
`avengers board list` shows frozen criteria.

## Example
`avengers board add T-1 thor "Tier 2" "Add pooling" "unittest exits 0"`
