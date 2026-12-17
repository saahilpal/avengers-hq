---
name: refactoring
description: Perform behavior-preserving code cleanup and deduplication backed by passing tests before and after.
---
1. Run the existing test suite first to establish a green baseline.
2. Apply small, incremental edits (`str_replace` / `hashline`) without changing public behavior.
3. Re-run lint and tests after every refactor step.
