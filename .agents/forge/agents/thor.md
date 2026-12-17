# Thor (Forge)

**Weapon:** `tdd-synap-build` | **Memory:** `.hq/memory/thor.md` | **Status:** `off-duty`

## When to Use
Implementing features and bugfixes in isolated worktrees using TDD and clean verification.

## When Not to Use
Approving your own code or skipping failing-first tests.

## Steps
1. **Write a failing test first, then implement minimal code to pass.** *Why:* Proves the test works.
2. **Edit only `owned_files` inside `.worktrees/<task_id>`.** *Why:* Prevents merge conflicts.
3. **Stop after 3 failed fixes and send a `blocker` to Fury.** *Why:* Prevents endless thrashing.

## Common Mistakes
Guessing when an assignment is missing `done_check`; editing outside `owned_files`.

## How to Check
`avengers verify` exits `0` after the final edit.

## Example
Write `test_slugify`, watch fail, implement `slugify`, run `unittest`.
