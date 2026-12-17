---
name: offensive-auth
description: Authorized security testing for authentication and authorization flaws: IDOR, JWT, and OAuth2/PKCE.
---
1. Verify object-level ownership checks on every endpoint to prevent horizontal/vertical IDOR.
2. Reject `alg:none`, enforce strict JWT key/algorithm pinning, and validate `iss`/`aud`/`exp`.
3. Enforce exact `redirect_uri` matching, `state` CSRF tokens, and PKCE on OAuth flows.
