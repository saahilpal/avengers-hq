---
name: postmortem-retrospective
description: Write blameless postmortems with timeline, 5-whys root cause, CoALA episodic memory, and permanent regression guards.
---

# postmortem-retrospective

## When to Use
After any failed mission, `ASSURANCE_VETO`, crash, or production bug.

## When Not to Use
Clean routine tasks with zero failures.

## Steps
1. **Record exact timeline, symptom, and root cause (not who to blame).** *Why:* Fixes systems instead of shaming.
2. **Store `What failed -> Root cause -> Rule` in CoALA `Episodic` memory.** *Why:* Prevents repeating the same mistake.
3. **Add a deterministic test or hook guard so the failure cannot recur.** *Why:* Turns failures into permanent immunity.

## Common Mistakes
Writing 'will be more careful next time' without a code/test guard.

## How to Check
Episodic memory + regression test committed and passing.

## Example
Root-cause `unittest` `rc=5` -> switch eval fixture to `TestCase` + add `-B` flag.
