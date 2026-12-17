---
name: tdd-blueprint
description: Execute minimal diffs in isolated worktrees and verify with lint + tests before completion.
---
1. Read only the sliced target, types, callers, and tests.
2. Add new unit tests for new behavior; never modify pre-existing protected tests.
3. Run `ruff check .` and `python3 -m unittest discover -s tests` before finishing.
