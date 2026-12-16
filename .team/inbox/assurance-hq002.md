# Assurance Verdict: `HQ-002` (`Tarka` + `Rakshak`)

- **Verdict:** **PASS** (with 1 minor non-blocking documentation hygiene finding)
- **Audited Artifacts:**
  - `.team/proposals/web-scraper-proposal.md`
  - `.team/proposals/workflow-superpowers-upgrade.md`
  - `.team/book/global-assets.md`
  - `.team/book/INDEX.md`
  - `bin/sutra`

## 1. Verification Matrix

| Check | Status | Evidence |
| :--- | :--- | :--- |
| **1. Zero fabricated URLs, star counts, or benchmarks (`unknown` used where unverified)** | **PASS** | All GitHub repo URLs (`unclecode/crawl4ai`, `D4Vinci/Scrapling`, `firecrawl/firecrawl`, `obra/superpowers`, `SnailSploit/Claude-Red`, `blacklanternsecurity/red-run`, `elementalsouls/Claude-BugHunter`, `mukul975/Anthropic-Cybersecurity-Skills`, `cloudstreet-dev/AI-Red-Teaming`), `https://diataxis.fr/`, and `https://www.cl.cam.ac.uk/~rja14/book.html` verified real. Unverified star counts, commit dates, and commercial book URLs/editions are explicitly marked `unknown`. Zero fabricated benchmarks. |
| **2. Zero unapproved installs or live skill activations** | **PASS** | `.agents/skills/` does not exist in HQ; `git status` shows only `.agents/`, `.team/`, `AGENTS.md`, `adapters/`, `bin/`, `hooks/`. Both proposals explicitly enforce `Pending Human Approval` / `Zero Installs Executed` / `No Unapproved Installs`. |
| **3. `global-assets.md` stays strictly in Central HQ; `bin/sutra` does NOT copy it** | **PASS** | `bin/sutra` (`cmd_init`, lines 34–54) creates a fresh `# Repo Knowledge Index` in `$REPO_ROOT/.team/book/INDEX.md`, symlinks only `$HQ_ROOT/.agents` (not `.team`), and never copies `.team/book/global-assets.md` into target repos. `global-assets.md` also carries the Central-HQ-only policy banner. |
| **4. Web scraper proposal enforces Untrusted Input Quarantine & polite retrieval** | **PASS** | `.team/proposals/web-scraper-proposal.md` mandates `robots.txt` compliance, rate limits, and no login/paywall/CAPTCHA bypass (lines 16, 54, 91), and defines an explicit `[QUARANTINE BOUNDARY: Inert Data Wrapper]` (Section 4, lines 65–93) treating all scraped content as untrusted data (`trust: "untrusted_external"`) with no write/shell/deploy tool triggers. |

## 2. Minor Non-Blocking Finding

- **Broken relative paths in `.team/book/INDEX.md` (lines 9–10):** `INDEX.md` lists `.team/book/web-scraper-proposal.md` and `.team/book/workflow-superpowers-upgrade.md`, whereas the actual files reside in `.team/proposals/web-scraper-proposal.md` and `.team/proposals/workflow-superpowers-upgrade.md` (consistent with `stack-proposal.md` on line 7). Recommend `Kosha`/`Lipi` update those two table paths in `.team/book/INDEX.md`.
