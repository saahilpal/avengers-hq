---
name: observability
description: Emit structured JSON logs with redacted secrets and clear error codes.
---

# observability

## When to Use
CLI, worker, or service error handling.

## When Not to Use
Static markdown edits.

## Steps
1. Read target state/files before acting.
2. Run: `python3 scripts/team_cli.py . . doctor`
3. Verify output before reporting.

## Typical AI Mistakes
- Silent failures or unstructured stacktrace dumps.

## Check
All responses return structured ToolResult JSON.
