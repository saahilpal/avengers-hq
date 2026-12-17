---
name: cap-command
description: Captain America's intake, sizing, delegation contracts, 2-round meetings, blocker escalation, and 5-line reporting.
---

# cap-command

## When to Use
Any multi-step mission where Captain America (`cap`) plans, delegates to specialist Heroes, chairs a meeting, or reports to the boss.

## When Not to Use
Writing production code directly (`cap` never writes or edits production code).

## Steps
1. **Restate the goal, assumptions, and runnable `done_checks` first.** *Why:* Prevents building the wrong thing.
2. **Size the job (`tiny` = 1 specialist Hero, no meeting; `medium`/`large` = kickoff + needed Heroes only).** *Why:* Avoids wasting time on tiny tasks.
3. **Send complete `AssignmentContract`s with disjoint `owned_files` and real runners.** *Why:* Workers never guess or overwrite each other.
4. **Cap meetings at 2 rounds and report to the boss in <=5 lines with raw `rc=0` proof.** *Why:* Zero fluff.

## Common Mistakes
Editing code as `cap`; spawning dummy `NO_OP` tasks; letting a Hero review their own code.

## How to Check
`avengers run "<mission>"` produces real committed changes, `APPROVE` receipt from `daredevil`, and `avengers logs` entry.

## Example
`avengers run "Add multiply(a, b) to app.py and test_multiply"` -> `cap` delegates to `thor` -> `daredevil` verifies -> `cap` reports.
