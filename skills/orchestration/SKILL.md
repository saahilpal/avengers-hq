---
name: orchestration
description: Intake, size job, route departments, enforce contracts, report proof.
---

# orchestration

## When to Use
Every job needing routing or delegation.

## When Not to Use
Single-line read-only question.

## Steps
1. Read target state/files before acting.
2. Run: `bin/frank run "<job>"`
3. Verify output before reporting.

## Typical AI Mistakes
- Skipping intake/sizing or spawning overlapping file owners.

## Check
events.jsonl has INTAKE..DONE and signed receipt.
