---
name: release-ship-discipline
description: Prepare clean releases with changelog notes, clean git status, CI parity, and post-merge verification.
---

# release-ship-discipline

## When to Use
Landing a completed branch, tagging a release, or pushing to `main`.

## When Not to Use
Mid-feature WIP commits on a feature branch.

## Steps
1. **Run the full local lint, unit, and eval suite after the final edit.** *Why:* Never rely on stale test runs.
2. **Verify `git status` is clean, zero secrets exist, and CI checks match local checks.** *Why:* Prevents broken `main` pushes.
3. **Write a concise release note with proof links and rollback steps.** *Why:* Makes releases auditable.

## Common Mistakes
Using `--no-verify`, force-pushing `main`, or shipping with untracked temp files.

## How to Check
`ruff check .`, `validate-hq.py`, `test-hq-v2.py`, and `git status` clean before push.

## Example
Merge `feat/*` with `--ff-only`, run `validate-hq.py`, push `origin main`.
