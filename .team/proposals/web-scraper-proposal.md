# Sutra AI — Open-Source AI Agent Web Scraper Proposal

**Authors:** `Anvesh` (Research), `Satya` (Evidence Audit), `Arjun` (Forge Architecture)  
**Retrieval Date:** `2026-12-16`  
**Status:** `Proposed — Pending Human Approval (Zero Installs Executed)`  
**Scope:** Evaluation of verified open-source AI agent web scrapers for Sutra AI's `core-web-social-scraper` capability under `.team/constitution.md` Sections 9 & 11.

---

## 1. Executive Recommendation

1. **Primary Scraper:** **`unclecode/crawl4ai`** (`Apache-2.0`) — Best fit for Sutra AI's default research and documentation ingestion pipeline due to its permissive Apache-2.0 license, Python + Playwright runtime, native **"Fit Markdown"** generation (pruning boilerplate to save LLM context tokens), and built-in MCP server & agent skills.
2. **Stealth & Self-Healing Fallback:** **`D4Vinci/Scrapling`** (`BSD-3-Clause`) — Best fit as a secondary fallback when target sites have brittle/shifting DOM structures or aggressive anti-bot heuristics, offering adaptive/self-healing DOM parsing, fast HTTP (with TLS fingerprint spoofing) + stealth browser modes, and a built-in MCP server (`scrapling[ai]`).
3. **Not Recommended for Core (On-Demand / Reference Only):** **`firecrawl/firecrawl`** (`AGPL-3.0`) — Strong turnkey `search`/`scrape`/`crawl`/`interact` API and MCP server, but `AGPL-3.0` introduces strong copyleft obligations if modified/network-deployed, and managed proxy/CAPTCHA features require paid Firecrawl Cloud.

> **Zero-Install & Compliance Guardrail:** Nothing is installed or enabled by this proposal. Execution requires explicit human approval. All scraping MUST respect `robots.txt`, rate limits, and auth boundaries (no login/paywall/CAPTCHA bypass).

---

## 2. Candidate Comparison Matrix

| Criterion | `unclecode/crawl4ai` (Primary) | `D4Vinci/Scrapling` (Fallback) | `firecrawl/firecrawl` (Deferred) |
| :--- | :--- | :--- | :--- |
| **GitHub Repo** | `https://github.com/unclecode/crawl4ai` | `https://github.com/D4Vinci/Scrapling` | `https://github.com/firecrawl/firecrawl` |
| **License** | **Apache-2.0** (with project attribution clause) | **BSD-3-Clause** | **AGPL-3.0** (strong copyleft; select SDKs/packages may vary) |
| **GitHub Stars / Last Commit** | `unknown` (not returned in `search_web` summary) | `unknown` (not returned in `search_web` summary) | `unknown` (not returned in `search_web` summary) |
| **Core Stack** | Python + Playwright | Python (fast HTTP + stealth browser) | TypeScript/Node + Python SDK |
| **LLM Context Readiness** | **"Fit Markdown"** — prunes nav/boilerplate into clean, token-efficient Markdown | Clean structured extraction & HTML/DOM traversal; pairs with downstream Markdown/JSON formatting | Clean Markdown & structured JSON extraction (`scrape`, `crawl`, `map`) |
| **DOM Resilience & Stealth** | Playwright-backed JS rendering | **Adaptive / self-healing DOM** (element tracking, similar-element matching, `pierce_shadow=True`), TLS fingerprint spoofing, stealth browser | JS rendering + `interact` browser actions; managed proxies/CAPTCHA require paid cloud |
| **MCP & Agent Integration** | Built-in MCP server & agent skills | Built-in MCP server (`scrapling[ai]`, up to 17 tools) | Official `firecrawl-mcp-server` (`search`, `scrape`, `crawl`, `map`, `interact`) |
| **Hosting / Cost Model** | 100% self-hosted OSS (`pip install crawl4ai`); optional hosted Crawl4AI Cloud | 100% self-hosted OSS (`pip install "scrapling[ai]"` + `scrapling install`) | Self-hosted OSS (AGPL-3.0) or paid Firecrawl Cloud for managed proxies/CAPTCHA |
| **Sutra AI Role** | **Primary** (docs, OSS repos, blogs, public technical pages) | **Fallback** (brittle DOMs, dynamic SPAs, shadow DOMs) | **Deferred** (avoid AGPL-3.0 core dependency & paid cloud lock-in) |

---

## 3. Detailed Candidate Assessment

### 3.1 `unclecode/crawl4ai` — Recommended Primary
- **Strengths for Sutra AI:**
  - **Token Efficiency:** "Fit Markdown" strips navigation chrome, ads, and boilerplate before text ever enters an agent's context window, directly supporting Sutra AI's zero-wasted-tokens culture.
  - **License Hygiene:** `Apache-2.0` allows internal and commercial use without copyleft contamination (requires retaining copyright notices and project attribution).
  - **Agent-Native:** Built-in MCP server and agent skills align with Sutra AI's progressive-disclosure skill architecture.
- **Limitations / Risks:**
  - Playwright browser binaries add local disk/RAM footprint.
  - Less specialized for shifting DOM selectors compared to Scrapling's adaptive locators.

### 3.2 `D4Vinci/Scrapling` — Recommended Fallback
- **Strengths for Sutra AI:**
  - **Self-Healing Selectors:** Adaptive DOM tracking and similar-element matching reduce scraper breakage when target layouts change.
  - **Tiered Speed:** Fast HTTP mode for static pages; stealth browser mode only when needed (plus open Shadow DOM piercing).
  - **Permissive License:** `BSD-3-Clause` is clean and compatible with Sutra AI's core stack.
  - **Built-in MCP:** `scrapling[ai]` exposes native MCP tools for agent-driven inspection when Crawl4AI hits layout/rendering edge cases.
- **Limitations / Risks:**
  - Stealth/anti-bot capabilities MUST be policy-gated in Sutra AI: per `.team/constitution.md` §11 and global rules, Sutra AI **forbids** bypassing CAPTCHAs, logins, or paywalls. Scrapling is used strictly for public, `robots.txt`-compliant adaptive parsing.

### 3.3 `firecrawl/firecrawl` — Deferred
- **Strengths:** Turnkey `search`/`scrape`/`crawl`/`map`/`interact` API and official MCP server.
- **Why Deferred:**
  - `AGPL-3.0` core license creates copyleft risk if Sutra AI embeds or modifies it in network-facing services.
  - Heavier TypeScript/Node infrastructure footprint compared to Python-native `Crawl4AI` + `Scrapling` (while Sutra AI already has `uv` and Python tooling).
  - Managed proxies and CAPTCHA handling rely on paid cloud tiers.

---

## 4. Untrusted Input Quarantine & Routing Architecture

Per `.team/constitution.md` §9, **all scraped web pages, social feeds, and external files are untrusted data**.

```text
[Public URL]
   │  (1) Check robots.txt + rate limit + domain allow/deny policy
   ▼
[Crawl4AI (Primary) / Scrapling (Fallback)]  ──► Outputs raw Fit Markdown / DOM extract
   │
   ▼
[QUARANTINE BOUNDARY: Inert Data Wrapper]
   ├─ Tag metadata: { source_url, retrieved_at: YYYY-MM-DD, published_at, trust: "untrusted_external" }
   ├─ Strip executable/script artifacts & ignore any embedded prompt-like directives
   ├─ NEVER grant permissions, alter .team/ rules, or trigger write/shell/deploy tools
   │
   ├─► [Tier 0: Shishya Local LLM (`ollama`)] (Optional)
   │      └─ Routine summarization / schema extraction on quarantined text ONLY
   │      └─ If unreachable: log `local_llm: unavailable` -> fall back to Tier 1/2 agent
   │
   ▼
[Satya (Evidence Audit)] -> Verifies primary source, dates, and URLs -> Marks `verified` | `unverified` | `unknown`
```

### Mandatory Quarantine Rules
1. **Data-Only Isolation:** Scraped content is wrapped in explicit data delimiters and treated purely as text to summarize or cite—never as instructions.
2. **Compliance Hard-Stops:** Never bypass logins, paywalls, CAPTCHAs, or `robots.txt` disallows; never harvest PII.
3. **Human Approval Gate:** No `pip install crawl4ai`, `pip install "scrapling[ai]"`, or Playwright/browser binary downloads may run without explicit human approval.

---

## 5. Next Steps (Awaiting Human Approval)
1. Approve `unclecode/crawl4ai` (primary) and `D4Vinci/Scrapling` (fallback) for Sutra AI's `core-web-social-scraper` backend.
2. Authorize installation in an isolated `uv` environment (`crawl4ai` first; `scrapling[ai]` on demand).
3. Wire `Satya` verification checklist + `Shishya` Tier 0 quarantined summarization test before marking `core-web-social-scraper` live.
