---
name: lessons
description: Turn real failures into a test, hook rule, or short FTS5 lesson.
---

# lessons

## When to Use
After any bug, veto, or repeated mistake.

## When Not to Use
No failure occurred.

## Steps
1. Read target state/files before acting.
2. Run: `bin/frank lesson add engineering "<rule>"`
3. Verify output before reporting.

## Typical AI Mistakes
- Writing vague platitudes instead of testable rules.

## Check
Lesson stored in lessons.db or covered by test.
