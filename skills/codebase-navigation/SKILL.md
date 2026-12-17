---
name: codebase-navigation
description: Locate exact symbols and read bounded line ranges before editing.
---

# codebase-navigation

## When to Use
Exploring any unfamiliar file or bug.

## When Not to Use
File already fully read in current turn.

## Steps
1. Read target state/files before acting.
2. Run: `rg -n "def |class " scripts/`
3. Verify output before reporting.

## Typical AI Mistakes
- Reading whole large files or guessing symbol names.

## Check
Exact file:line cited before editing.
