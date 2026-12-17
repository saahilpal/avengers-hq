---
name: debugging
description: Diagnose root cause from failing tracebacks and avoid repeating rejected approaches.
---
1. Inspect the exact failing assertion or traceback line first.
2. Check `rejected_approaches` and `.workrig/lessons.jsonl` before editing.
3. Fix the root cause with minimal diff; never silence exceptions.
