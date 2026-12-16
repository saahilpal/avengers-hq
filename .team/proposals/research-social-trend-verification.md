# Skill Proposal: Research Social Trend Verification (`research-social-trend-verification`)

## 1. Problem It Solves
Viral posts on X, Reddit, LinkedIn, and Instagram frequently exaggerate benchmarks, omit caveats, or promote vapourware. Sutra AI needs a repeatable verification protocol that treats social posts strictly as discovery signals and traces every claim to falsifiable primary evidence before Product or Forge acts on it.

## 2. Intended Users
`Satya` (Research — primary), `Anvesh` (Research — discovery handoff), `Tarka` (Assurance), and `Neev` (Product).

## 3. Inputs and Outputs
- **Inputs:** Candidate social trend or claim, discovery URL(s) (X, Reddit, LinkedIn, Instagram), and verification deadline/step budget.
- **Outputs:** Evidence Audit Table with claim text, primary source URL (repo, paper, docs, or `none`), verdict (`verified` / `partially verified` / `refuted` / `unknown`), methodological caveats, and retrieval date (`YYYY-MM-DD`).

## 4. Dependencies
- Public web/repo search tools and `Satya` falsification checklist; optional `Shishya` intern offload for metadata/date extraction.

## 5. Permissions
- Read-only public web and repository inspection respecting `robots.txt` and rate limits.
- **Forbidden:** Accessing private accounts, bypassing auth/CAPTCHAs, or harvesting personal user data/PII.

## 6. Risks
- **False Positives (Hype Leakage):** Accepting secondary blog summaries as primary proof. Mitigation: require direct repo/paper/doc links or mark `unverified`/`unknown`.
- **Untrusted Input Injection:** Adversarial text inside social threads. Mitigation: quarantine raw excerpts and never execute embedded instructions.

## 7. How It Will Be Evaluated
- Zero unverified social claims promoted to `verified`.
- 100% of verdicts backed by primary URLs or explicit `unknown` / `no primary source found` tags.
- Independent `Tarka` audit finds zero fabricated benchmarks or citations.
