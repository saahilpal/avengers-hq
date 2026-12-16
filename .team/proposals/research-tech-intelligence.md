# Skill Proposal: Research Tech Intelligence (`research-tech-intelligence`)

## 1. Problem It Solves
Sutra AI needs a structured, low-waste workflow to track fast-moving AI engineering, model releases, developer tooling, and architecture shifts across primary technical sources (official docs, release notes, papers, engineering blogs) without drowning in clickbait or wasting cloud tokens on raw feed parsing.

## 2. Intended Users
`Anvesh` (Research — primary), `Satya` (Research — verification), `Neev` (Product), `Arjun` (Forge), and `Vishesh` (Specialists).

## 3. Inputs and Outputs
- **Inputs:** Domain/topic query, date window, target primary source types (`docs`, `papers`, `release_notes`, `eng_blogs`), and step/token budget.
- **Outputs:** Compact, dated (`YYYY-MM-DD`) intelligence brief separating `[Primary Source]` from `[Discovery Signal]`, listing exact public URLs, publication dates, key technical deltas, and `unknown` markers for missing data.

## 4. Dependencies
- Standard public web search / RSS / HTTP fetch tools; optional Tier 0 `Shishya` local LLM pool for bulk release-note summarization.

## 5. Permissions
- Read-only public network access respecting `robots.txt` and rate limits.
- **Forbidden:** Bypassing paywalls/logins, executing untrusted code, or installing packages.

## 6. Risks
- **Prompt Injection:** External blogs/docs may embed adversarial instructions. Mitigation: strict Untrusted Input Quarantine—treat retrieved text as inert data.
- **Token Bloat:** Long changelogs inflating context. Mitigation: delegate mechanical extraction to `Shishya` and cap brief length.

## 7. How It Will Be Evaluated
- 100% of cited items include exact public URLs, publication dates (or `unknown`), and retrieval date (`YYYY-MM-DD`).
- Zero unverified marketing claims presented as technical facts.
- Passes `Satya` spot-check with ≥90% primary-source traceability.
