---
name: secrets-hygiene
description: Prevent credential leaks with env -i stripping, .gitignore guards, and entropy/pattern auditing.
---
1. Never hardcode API keys, tokens, or `.env*` secrets in source, tests, or logs.
2. Strip cloud/project secrets via `env -i` before spawning untrusted or agent subprocesses.
3. Rotate any exposed credential immediately and verify clean git history.
