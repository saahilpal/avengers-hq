---
name: token-cost-optimizer
description: Cut token spend and latency using Jarvis-Lite local offload, 1-line startup indexes, and context budgets.
---

# token-cost-optimizer

## When to Use
Planning multi-Hero runs, reducing context bloat, or routing cheap tasks to local Ollama.

## When Not to Use
Security audits or hard architecture decisions that require frontier models.

## Steps
1. **Load only names + 1-line descriptions at startup; pull full skills/MCP schemas on demand.** *Why:* Prevents upfront context flooding.
2. **Offload bounded summaries/classification (<2k chars) to `avengers intern` (`qwen2.5:3b`).** *Why:* Saves cloud tokens at ~68 tok/s.
3. **Cap Context Capsules and track savings via `avengers cost`.** *Why:* Makes token efficiency measurable.

## Common Mistakes
Sending 50k-char logs to a small local model or loading 10 MCP servers into every turn.

## How to Check
`avengers cost` shows local offload tok/s, USD saved, and bounded capsule sizes.

## Example
Run `avengers intern --model qwen2.5:3b` for intake summary and `avengers cost` to verify.
