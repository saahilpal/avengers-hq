---
name: system-design
description: Design minimal modular boundaries without speculative abstractions.
---

# system-design

## When to Use
New modules or interface changes.

## When Not to Use
Single-function bugfix.

## Steps
1. Read target state/files before acting.
2. Run: `git ls-files | sort`
3. Verify output before reporting.

## Typical AI Mistakes
- Over-engineering abstractions with only one caller.

## Check
Design fits existing patterns with minimal diff.
