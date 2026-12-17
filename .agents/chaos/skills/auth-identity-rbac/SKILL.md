---
name: auth-identity-rbac
description: Implement OAuth2/OIDC, PKCE, short-lived JWTs with refresh rotation, RBAC/ABAC checks, and rate limiting. Do NOT use for public static assets.
---

# auth-identity-rbac

## When to Use
Adding or auditing authentication, session cookies, tokens, permissions, or multi-tenant boundaries.

## When Not to Use
Public read-only static content with zero user identity or state.

## Steps
1. Use OAuth2/OIDC with PKCE and `state` validation; pin allowed `alg` (forbid `alg: none`).
2. Issue short-lived access tokens + rotated `HttpOnly; Secure; SameSite=Lax` refresh tokens.
3. Enforce RBAC/ABAC object-level authorization inside every handler (prevent IDOR).
4. Add CSRF protection, strict CORS allowlists, and per-IP/user rate limits.

## Common Mistakes
- Checking roles only in frontend UI or trusting unverified JWT claims (why: trivial bypass via direct API call).

## How to Check
Run authz tests verifying 401 on missing/expired tokens and 403 on cross-tenant/unauthorized access.

## Example
Endpoint verifies JWT signature + `exp`, checks `org_id == resource.org_id`, and rejects cross-tenant reads.
