---
name: api-contracts
description: Define typed request/response schemas and run contract tests.
---

# api-contracts

## When to Use
HTTP, CLI, or cross-module boundary changes.

## When Not to Use
Internal private helper changes.

## Steps
1. Read target state/files before acting.
2. Run: `python3 -B -m unittest discover -p "test_*contract*.py"`
3. Verify output before reporting.

## Typical AI Mistakes
- Returning 200/ok on invalid payloads or breaking callers.

## Check
Contract tests pass for valid and invalid inputs.
