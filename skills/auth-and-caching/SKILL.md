---
name: auth-and-caching
description: Implement OAuth2/JWT/RBAC auth boundaries and idempotent Redis cache/queue patterns. Do NOT use for public static assets.
---

# auth-and-caching

## When to Use
Adding authentication, session cookies, object-level RBAC, rate limits, Redis caching, or async job queues.

## When Not to Use
Public static content with zero user identity, state, or background jobs.

## Steps
1. Pin JWT `alg`, enforce object-level RBAC in every handler, and use `HttpOnly; Secure; SameSite=Lax` cookies.
2. Deduplicate queued jobs with `idempotency_key`, bound retries with jitter, and set explicit cache TTLs.
3. Run: `python3 -B -m unittest discover -p "test_*auth*.py"`

## Typical AI Mistakes
- Checking roles only in frontend UI or retrying non-idempotent jobs without deduplication.

## Check
401/403 authz boundary tests and duplicate-job idempotency tests pass.
