---
name: conflict-escalation-triage
description: Resolve Hero deadlocks, disagree threads, and unanswered blockers within 2 meeting rounds and clear ownership.
---

# conflict-escalation-triage

## When to Use
When two Heroes disagree on design/risk or an unanswered blocker stalls a wave.

## When Not to Use
Normal execution with no blockers or disagreements.

## Steps
1. **Collect both positions with concrete `file:line` or test evidence.** *Why:* Opinions without evidence waste rounds.
2. **Run at most 2 rounds in `meetings.py`; if unresolved, Leader decides.** *Why:* Prevents infinite debate loops.
3. **Assign one owner and one runnable next check.** *Why:* Unowned actions never happen.

## Common Mistakes
Letting blockers sit in inbox without escalating to `cap`; holding >2 rounds.

## How to Check
`.hq/meeting.md` records Decision, Owners, and Next Actions.

## Example
`deliver_pending_mail` escalates expired `ask` -> `cap` chairs 2-round triage -> owner unblocked.
