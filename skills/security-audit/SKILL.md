---
name: security-audit
description: Check auth boundaries, input validation, command injection, path traversal, and secret hygiene.
---
1. Never trust unvalidated paths, URLs, or shell arguments (`shell=True` forbidden).
2. Strip secrets via `env -i` and never log or commit tokens/keys.
3. Validate authorization and fail closed on missing/malformed inputs.
