---
name: avengers-orchestrator
description: Route any coding mission through Nick Fury intake, sizing, optional kickoff meeting, parallel worktrees, independent review, and short report.
---

# avengers-orchestrator

## When to Use
Any non-trivial repo task where Nick Fury coordinates Heroes.

## When Not to Use
A 1-line question that needs no file edits or repo checks.

## Steps
1. **Restate the goal, assumptions, and runnable done-checks first.** *Why:* Prevents building the wrong thing from a messy prompt.
2. **Size the job (`tiny` = 1 Hero, no meeting; `medium`/`large` = kickoff meeting + needed Heroes only).** *Why:* Avoids wasting tokens and time on tiny tasks.
3. **Reject incomplete assignments (`goal`, `owned_files`, `tools`, `skills`, `limits`, `done_check`, `report_to`).** *Why:* Forces clarity before guessing.
4. **Deliver Maildir inbox messages between turns and escalate blockers to Fury.** *Why:* Prevents silent stalls across parallel workers.
5. **Require a fresh-context Hero review (`daredevil`/`hawkeye`) before merging.** *Why:* Implementers miss their own bugs.

## Common Mistakes
Running a kickoff meeting for a tiny 1-line fix; letting a Hero approve their own code.

## How to Check
`avengers run "<mission>"` exits `0` and `.hq/log.md` + `events.jsonl` record every stage.

## Example
`avengers run "Add multiply helper and test it"` -> `tiny` -> `thor` -> `daredevil` APPROVE -> 4-line Fury report.
