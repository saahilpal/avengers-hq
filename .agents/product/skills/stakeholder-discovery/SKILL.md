---
name: stakeholder-discovery
description: Extract true user intent, missing edge cases, constraints, and runnable done-checks from short messy prompts.
---

# stakeholder-discovery

## When to Use
At intake when a human prompt is short, ambiguous, or missing failure cases.

## When Not to Use
When a frozen spec and acceptance tests already exist.

## Steps
1. **Restate the goal in 1 plain sentence and surface hidden assumptions.** *Why:* Catches misunderstandings before coding.
2. **List 3–5 likely edge cases (empty, invalid, concurrent, offline, crash).** *Why:* Boss shouldn't have to spoon-feed edge cases.
3. **Define runnable `done_checks` before dispatching builders.** *Why:* Gives Assurance a clear bar.

## Common Mistakes
Asking 10 trivial questions instead of proposing sensible defaults and flagging real risks.

## How to Check
Intake payload has `goal`, `assumptions`, and runnable `done_checks`.

## Example
Prompt 'Add billing' -> intake flags webhooks, idempotency, retries, and refund edge cases.
