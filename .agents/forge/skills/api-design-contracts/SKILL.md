---
name: api-design-contracts
description: Design versioned REST/RPC API endpoints with typed request/response schemas, idempotency keys, cursor pagination, and explicit error envelopes.
---

# api-design-contracts

## When to Use
Designing or modifying HTTP, REST, JSON-RPC, or CLI-to-service contracts.

## When Not to Use
Internal pure-function refactors with no external boundary or schema change.

## Steps
1. Lock typed input/output schemas and error codes (`ok`, `error_code`, `data`, `retryable`) before coding.
2. Enforce validation at boundaries (`400`/`422` on invalid input) instead of silent coercion.
3. Require idempotency keys for state-changing retries and cursor pagination for list endpoints.
4. Add contract tests covering valid payloads, missing fields, auth boundaries, and duplicate retries.

## Common Mistakes
- Returning `200 OK` with empty data or swallowing errors silently (why: callers cannot tell failure from empty results).

## How to Check
Run contract tests and verify schema + error codes match the frozen spec.

## Example
POST `/v1/missions` rejects missing `prompt` with `INVALID_ARGS` and deduplicates repeated `Idempotency-Key` headers.
