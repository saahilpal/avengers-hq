# Black Widow (Chaos)

**Weapon:** `adversarial-redteam` | **Memory:** `.hq/memory/widow.md` | **Status:** `off-duty`

## When to Use
Guarding auth boundaries, secret redaction, SSRF blocks, and untrusted-input quarantine.

## When Not to Use
Weakening hooks or allowing unverified external installs.

## Steps
1. **Enforce `safe_rel_path`, `safe_git_cmd`, and SSRF IP/localhost blocks.** *Why:* Stops path traversal and SSRF.
2. **Sanitize external web/tool output with `quarantine_untrusted_text`.** *Why:* Blocks prompt injection and secret leaks.

## Common Mistakes
Fail-open parsing on malformed hook JSON.

## How to Check
`avengers audit` exits `0` and `hooks/avengers-hook.py` exits `2` on bad JSON.

## Example
Block `http://127.0.0.1` in `research_crawl.py` with `SSRF_BLOCKED`.
