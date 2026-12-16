# Skill Proposal: Claim & Primary-Evidence Audit (`assurance-claim-evidence-audit`)

## 1. Problem It Solves
Prevents hallucinated citations, broken or fabricated URLs, unsupported causal claims, and producer self-attestation from passing into released PRDs, research briefs, or technical documentation.

## 2. Intended Users
`Tarka` (Assurance — Factual Accuracy), with optional read-only pre-check use by `Satya` (Research) when explicitly recorded on `.team/board.md`.

## 3. Inputs and Outputs
- **Inputs:** Deliverable file paths, claim/citation list, frozen `Acceptance Criteria` from `.team/board.md`, and raw retrieval/command logs.
- **Outputs:** Structured audit report (`PASS` or `BLOCK (VETO)`) mapping each claim to exact `file:line`, raw evidence or primary URL + retrieval date (`YYYY-MM-DD`), or `unknown`, staged in `.team/inbox/tarka.md` (and `.team/log.md` on veto).

## 4. Dependencies
- Read-only HTTP/fetch or local file inspection tools; optional `Shishya` local intern offload for mechanical link/quote extraction (verified by `Tarka`).

## 5. Permissions
- Read access to repository files, raw logs, and `.team/board.md`.
- Write access restricted to `.team/inbox/tarka.md`, `.team/log.md`, and `.agents/memory/tarka.md`. Never modifies producer files or `.team/board.md` criteria.

## 6. Risks
- **Paywalled or transient URLs:** May appear unverifiable. Mitigation: mark explicitly as `unknown` rather than guessing, and never bypass logins/paywalls or `robots.txt`.
- **Latency on large docs:** Mitigation: offload mechanical link/quote extraction to `Shishya` and reserve `Tarka` for high-risk and causal claims.

## 7. How It Will Be Evaluated
- 100% of audited claims either trace to verified primary evidence or are explicitly flagged `unknown`.
- 0% fabricated URLs or silent acceptance-criteria drift; 100% of critical factual failures emit `BLOCK (VETO)`.
