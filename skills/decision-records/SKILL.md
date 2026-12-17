---
name: decision-records
description: Record one canonical decision when trade-offs affect multiple departments.
---

# decision-records

## When to Use
Architectural forks or resolved conflicts.

## When Not to Use
Trivial local style choices.

## Steps
1. Read target state/files before acting.
2. Run: `cat .team_state/jobs/*/events.jsonl`
3. Verify output before reporting.

## Typical AI Mistakes
- Two agents making contradicting assumptions.

## Check
Single decision record saved on disk.
