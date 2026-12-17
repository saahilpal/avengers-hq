---
name: security-audit
description: Scan diff and repo for injections, authz gaps, and unsafe sinks.
---

# security-audit

## When to Use
Auth, user input, network, or file-path handling.

## When Not to Use
Pure math helper with no I/O.

## Steps
1. Read target state/files before acting.
2. Run: `bin/frank audit`
3. Verify output before reporting.

## Typical AI Mistakes
- Trusting unsanitized paths, shell=True, or unpinned URLs.

## Check
bin/frank audit returns 0 findings.
