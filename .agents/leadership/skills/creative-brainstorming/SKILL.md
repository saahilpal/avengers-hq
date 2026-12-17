---
name: creative-brainstorming
description: Explore 3+ divergent options, challenge assumptions, and converge on the simplest design before writing code.
---

# creative-brainstorming

## When to Use
Starting an open-ended feature, UI redesign, or ambiguous architecture problem.

## When Not to Use
Tiny 1-line bugfixes with an obvious single solution.

## Steps
1. **Generate 3 distinct approaches (minimal, balanced, ambitious) before picking one.** *Why:* Prevents locking into the first mediocre idea.
2. **Ask what happens if we delete a requirement or invert the assumption.** *Why:* Often reveals a 10x simpler design.
3. **Converge to 1 chosen option with explicit non-goals before coding.** *Why:* Stops scope creep mid-build.

## Common Mistakes
Jumping straight to code on the first idea; brainstorming endlessly without converging.

## How to Check
Chosen design states 2+ rejected alternatives and why.

## Example
Compare SQLite vs JSONL vs in-memory queue -> pick `events.jsonl` + `flock` for crash recovery.
