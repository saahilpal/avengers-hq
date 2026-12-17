---
name: verification-before-completion
description: Never claim fixed or done without fresh passing test and lint command output in this turn.
---
1. Identify the exact verification command (`ruff check .`, `unittest`, `pytest`).
2. Run it fresh after your final edit; never rely on cached or prior-turn results.
3. Report only observed exit codes, counts, and file paths.
