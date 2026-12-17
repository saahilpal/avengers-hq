---
name: docs-lookup
description: Verify installed library versions and read current official docs.
---

# docs-lookup

## When to Use
Before using external libraries or unfamiliar APIs.

## When Not to Use
Pure stdlib code already verified in repo.

## Steps
1. Read target state/files before acting.
2. Run: `python3 -m pip show <pkg> || head -n 40 README.md`
3. Verify output before reporting.

## Typical AI Mistakes
- Hallucinating deprecated or non-existent API methods.

## Check
Claim cites exact local version and doc URL.
