---
name: threat-modeling
description: Identify trust boundaries, untrusted data, and abuse paths.
---

# threat-modeling

## When to Use
New endpoints, hooks, or external integrations.

## When Not to Use
Trivial internal formatting.

## Steps
1. Read target state/files before acting.
2. Run: `rg -n "subprocess|eval|open\(" scripts/`
3. Verify output before reporting.

## Typical AI Mistakes
- Assuming external input or repo files are trusted.

## Check
Boundaries and mitigations documented.
