---
name: context-hygiene
description: Keep context in the 40-60% smart zone using Research -> Plan -> Implement splits, Context Capsules, and Save-and-Clear handoffs.
---

# context-hygiene

## When to Use
Multi-file features, deep research, or long sessions approaching compaction or context rot.

## When Not to Use
Single-file tiny fixes solvable in under 5 tool calls.

## Steps
1. Run `avengers map` before broad file reads; inspect only target symbols/ranges.
2. Split non-trivial work into `research` -> `plan` -> `implement` phases on `.hq/board.md`.
3. Pass isolated Context Capsules (`hero + skills + top memories`) instead of full transcripts.
4. At ~50% context, save state via `avengers memory add` + `handoff` snapshot, then reset context cleanly.

## Common Mistakes
- Loading every `SKILL.md` and MCP schema upfront (why: floods context and degrades tool accuracy).

## How to Check
Context Capsules stay concise, `events.jsonl` records every stage, and `avengers verify` passes after reset.

## Example
Before building auth, save a 5-line plan in `.hq/board.md`, clear the research thread, and spawn `thor` with a fresh capsule.
