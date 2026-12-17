---
name: risk-threat-prioritization
description: Rank engineering, security, and schedule risks by blast radius and likelihood before execution starts.
---

# risk-threat-prioritization

## When to Use
Planning `medium` or `large` missions touching auth, data, hooks, or external inputs.

## When Not to Use
Tiny isolated helper functions with no external state.

## Steps
1. **List top risks across data loss, security/SSRF, concurrency, and rollback.** *Why:* Covers blind spots outside happy paths.
2. **Rank by `blast_radius x likelihood` and attach a concrete mitigation.** *Why:* Focuses effort on what actually hurts.
3. **Require mitigation verification before `REVIEW_GATE` approves.** *Why:* Turns risk lists into real checks.

## Common Mistakes
Listing generic risks ('might fail') with no concrete mitigation or owner.

## How to Check
Top risks have owners and runnable checks in `board.md`.

## Example
Flag SSRF + prompt injection on web crawl -> mitigate with `_SafeRedirectHandler` + `quarantine_untrusted_text`.
