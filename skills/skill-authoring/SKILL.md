---
name: skill-authoring
description: Write <=100-line skills with clear triggers, mistakes, and checks.
---

# skill-authoring

## When to Use
Creating or updating any SKILL.md.

## When Not to Use
Normal coding tasks.

## Steps
1. Read target state/files before acting.
2. Run: `bin/frank skill audit`
3. Verify output before reporting.

## Typical AI Mistakes
- Exceeding 100 lines or omitting When Not to Use.

## Check
bin/frank skill audit passes with 0 issues.
