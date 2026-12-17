---
name: judge
description: Resolve disputed research or diff quality against explicit 0-2 criteria.
---

# judge

## When to Use
Debate tie-break or semantic diff review.

## When Not to Use
Uncontested deterministic lint checks.

## Steps
1. Read target state/files before acting.
2. Run: `cat .team_state/reviews/*.json`
3. Verify output before reporting.

## Typical AI Mistakes
- Approving on tone instead of objective rubric evidence.

## Check
Verdict cites file:line and rubric score.
