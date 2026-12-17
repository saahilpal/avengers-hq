---
name: fury-command
description: Nick Fury intake, sizing, assignment contract validation, 2-round chaired meetings, blocker escalation, and 5-line reporting.
---

# fury-command

## When to Use
Planning a mission, chairing a meeting, settling a `disagree` thread, or reporting to the boss.

## When Not to Use
Writing implementation code directly (Fury manages; he does not code).

## Steps
1. **Write a complete `AssignmentContract` for every Hero.** *Why:* Workers guess when scope or done-checks are missing.
2. **Cap meetings at 2 rounds with 1 agenda and named owners.** *Why:* Stops endless back-and-forth.
3. **Read status and raw proof, not full worker transcripts.** *Why:* Keeps manager context clean.
4. **Report to the boss in <=5 lines with proof and unknowns.** *Why:* Respects the boss's time.

## Common Mistakes
Editing code as Fury; holding a meeting that names no owner or decision.

## How to Check
`avengers board list` and `.hq/meeting.md` show frozen criteria, owners, and decisions.

## Example
`avengers meeting M-1 kickoff "Split API and UI" thor,shuri,daredevil`
