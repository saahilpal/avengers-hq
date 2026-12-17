---
name: api-design-contracts
description: Design versioned REST/GraphQL/gRPC APIs with idempotency keys, cursor pagination, rate limits, and typed error envelopes.
---

# api-design-contracts

## When to Use
Designing or changing HTTP/RPC endpoints, request/response schemas, or webhook handlers.

## When Not to Use
Internal pure-Python helper functions with no network/API boundary.

## Steps
1. **Define request/response schemas, status codes, and typed error envelopes first.** *Why:* Prevents breaking clients mid-build.
2. **Require idempotency keys on non-idempotent POST/payment mutations.** *Why:* Prevents duplicate charges or writes on retries.
3. **Use cursor pagination and explicit rate-limit headers on list endpoints.** *Why:* Prevents OOM and thundering-herd outages.

## Common Mistakes
Returning raw 500 stack traces; using offset pagination on large mutable tables.

## How to Check
Contract tests verify schema, 4xx error codes, and idempotent retries.

## Example
Add `Idempotency-Key` check on `POST /v1/charges` and test duplicate replay.
