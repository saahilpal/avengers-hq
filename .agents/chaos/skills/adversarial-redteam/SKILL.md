---
name: adversarial-redteam
description: Loki, Black Widow & Punisher's Chaos weapon—hunt edge cases, race conditions, IDOR/SQLi/XSS/SSRF/JWT/secret leaks, and workflow loopholes before code ships.
---

# Adversarial Red-Team (Chaos Armory)

**Loki** breaks assumptions, **Black Widow** guards auth/secrets/untrusted inputs, and **Punisher** hunts real security and workflow gaps.

## Protocol
1. **Edge-Case Stress (Loki):** Probe boundary inputs, empty/null/Unicode payloads, concurrency races, and `set -euo pipefail` traps.
2. **Security Boundary Audit (Black Widow):** Check auth checks, IDORs, injection (SQLi/XSS/command), SSRF, path traversal, and hardcoded secrets.
3. **Workflow Gap Hunt (Punisher):** Test whether hooks, CLI flags, permissions, or fallbacks can be bypassed silently.
4. **Report:** Log reproducible findings with `file:line` in `.hq/inbox/chaos.md`—never leave a P0 gap unpatched.
