# Handoff: `workflow-scraper`

- **Status:** `completed` (zero installs executed)
- **Summary:**
  1. Created `.team/proposals/web-scraper-proposal.md` as Anvesh + Satya + Arjun comparing `unclecode/crawl4ai` (Apache-2.0), `D4Vinci/Scrapling` (BSD-3-Clause), and `firecrawl/firecrawl` (AGPL-3.0).
  2. Recommended `Crawl4AI` as primary (Apache-2.0, Fit Markdown, MCP) + `Scrapling` as stealth/self-healing fallback, with strict Untrusted Input Quarantine and `robots.txt`/auth compliance.
  3. Created `.team/proposals/workflow-superpowers-upgrade.md` detailing Sutra AI's adoption of `obra/superpowers` 6-stage workflow integrated with Tier 0–3 routing and `Shishya` local-LLM offload.
  4. Verified all 4 upstream repos/licenses via live `search_web` (`2026-12-16`); marked unverified star counts and commit dates `unknown`.
- **Artifacts/Paths:**
  - `/Users/nitrousoxide/ai-company-hq/.team/proposals/web-scraper-proposal.md`
  - `/Users/nitrousoxide/ai-company-hq/.team/proposals/workflow-superpowers-upgrade.md`
  - `/Users/nitrousoxide/ai-company-hq/.team/inbox/workflow-scraper.md`
- **Evidence/URLs:**
  - `https://github.com/unclecode/crawl4ai` (Apache-2.0, Fit Markdown, Playwright, MCP server & skills — verified via `search_web` 2026-12-16)
  - `https://github.com/D4Vinci/Scrapling` (BSD-3-Clause, adaptive/self-healing DOM, fast HTTP + stealth browser, MCP server `scrapling[ai]` — verified via `search_web` 2026-12-16)
  - `https://github.com/firecrawl/firecrawl` (AGPL-3.0, TS/Node + Python SDK, search/scrape/crawl/interact API + MCP, paid cloud for managed proxies/CAPTCHA — verified via `search_web` 2026-12-16)
  - `https://github.com/obra/superpowers` (brainstorming, `using-git-worktrees`, `writing-plans`, `test-driven-development`, `subagent-driven-development` — verified via `search_web` 2026-12-16)
- **Open Risks/Unknowns:**
  - Exact GitHub star counts and latest commit dates were not returned in `search_web` summaries and are marked `unknown`.
  - Both proposals are pending explicit human approval before any package installation (`crawl4ai`, `scrapling[ai]`) or live skill activation.
