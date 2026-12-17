---
name: release-rollback
description: Verify clean uninstall/rollback path before shipping.
---

# release-rollback

## When to Use
Installer, hook, or release changes.

## When Not to Use
Draft exploration.

## Steps
1. Read target state/files before acting.
2. Run: `bin/frank uninstall && git status --short`
3. Verify output before reporting.

## Typical AI Mistakes
- Leaving untracked clutter or broken repo state on uninstall.

## Check
Clean status after uninstall and re-install.
