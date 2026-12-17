---
name: api-contracts
description: Design backwards-compatible REST/JSON APIs with strict schema validation and contract tests.
---
1. Validate all request inputs at the boundary and fail closed with clear HTTP status codes.
2. Keep response schemas backwards-compatible; never break existing fields silently.
3. Add contract tests covering valid, malformed, and unauthorized payloads.
