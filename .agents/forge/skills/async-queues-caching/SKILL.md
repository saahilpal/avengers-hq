---
name: async-queues-caching
description: Design Redis cache-aside/invalidation, idempotent background queues, dead-letter queues, and backoff with jitter. Do NOT use for simple synchronous scripts.
---

# async-queues-caching

## When to Use
Offloading slow jobs, adding Redis caching, or preventing duplicate/thundering-herd retries.

## When Not to Use
Fast synchronous in-process functions with no external queues or shared cache.

## Steps
1. Make every queued job idempotent via unique `idempotency_key` deduplication.
2. Bound retries with exponential backoff + jitter and route permanent failures to a Dead-Letter Queue.
3. Use cache-aside with explicit TTLs and write-through/delete invalidation on mutations.
4. Set bounded queue depths and timeouts to enforce backpressure.

## Common Mistakes
- Retrying non-idempotent side effects or caching without TTLs (why: causes duplicate charges and stale data).

## How to Check
Test duplicate job delivery (runs once), timeout/DLQ routing, and cache invalidation on update.

## Example
Webhook worker checks `idempotency_key` in Redis/SQLite before processing and moves 3x failures to DLQ.
