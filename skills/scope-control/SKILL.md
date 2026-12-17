---
name: scope-control
description: Enforce owned_files boundaries and reject unrequested edits.
---

# scope-control

## When to Use
Any task with explicit file restrictions or read-only questions.

## When Not to Use
Unrestricted greenfield prototype.

## Steps
1. Read target state/files before acting.
2. Run: `git diff --name-only HEAD`
3. Verify output before reporting.

## Typical AI Mistakes
- Editing neighboring files or refactoring unasked code.

## Check
bin/frank ratchet returns ok=true.
