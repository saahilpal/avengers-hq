---
name: adversarial-redteam
description: Hunt edge cases, race conditions, SSRF, prompt injection, secret leaks, and hook bypasses before release.
---

# adversarial-redteam

## When to Use
Reviewing security boundaries, untrusted inputs, concurrency, or hooks.

## When Not to Use
Routine formatting or typo fixes.

## Steps
1. **Test malformed JSON, `..` path traversal, symlinks, and concurrent writes.** *Why:* AI code often only handles clean inputs.
2. **Check `avengers audit` for MCP03 hidden Unicode and hardcoded secrets.** *Why:* Catches invisible instruction smuggling.
3. **Fail closed on hook parse errors or missing receipts.** *Why:* Fail-open security hooks can be bypassed.

## Common Mistakes
Testing only happy paths; ignoring symlink or race conditions.

## How to Check
`avengers audit` returns `ok: true` with `0` CRITICAL/HIGH findings.

## Example
Send malformed JSON to `hooks/avengers-hook.py PreToolUse` and verify exit code `2`.
