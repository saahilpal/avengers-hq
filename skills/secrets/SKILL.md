---
name: secrets
description: Detect and redact API keys, private keys, and high-entropy tokens.
---

# secrets

## When to Use
Any commit, log, hook, or memory write.

## When Not to Use
Never skip.

## Steps
1. Read target state/files before acting.
2. Run: `bin/frank audit`
3. Verify output before reporting.

## Typical AI Mistakes
- Logging raw env vars or committing .env secrets.

## Check
Zero CRITICAL secret findings in audit.
