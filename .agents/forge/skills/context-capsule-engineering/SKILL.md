---
name: context-capsule-engineering
description: Prevent context rot using 1-line startup indexes, isolated Context Capsules, and crash-safe compaction snapshots.
---

# context-capsule-engineering

## When to Use
Designing prompts, subagent capsules, or long-running multi-step harnesses.

## When Not to Use
One-shot single-turn queries.

## Steps
1. **Show only skill/tool names + 1-line descriptions at startup.** *Why:* Keeps initial context small and sharp.
2. **Pack only the Hero `.md`, <=3 relevant `SKILL.md`s, and top 5 active memories per capsule.** *Why:* Eliminates irrelevant noise.
3. **Save `active_task` and `touched_files` on `PreCompact` for clean restore.** *Why:* Survives context resets.

## Common Mistakes
Dumping all 37 skills and full transcripts into every subagent prompt.

## How to Check
Compiled capsule stays concise and loads only searched skills.

## Example
`compile_context_capsule` writes `.hq/capsules/<mid>/n1.md` with top 5 CoALA memories.
