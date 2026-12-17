---
name: cutoff
description: Stop after 3 identical failures or budget exhaustion and escalate.
---

# cutoff

## When to Use
Repeated failures or runaway loops.

## When Not to Use
First attempt on a clear task.

## Steps
1. Read target state/files before acting.
2. Run: `grep -c fingerprint .team_state/jobs/*/events.jsonl`
3. Verify output before reporting.

## Typical AI Mistakes
- Retrying the exact same broken command 5+ times.

## Check
Loop stops at <=3 repeats and records lesson.
