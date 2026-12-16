# Skill Proposal: Security, Untrusted-Input & Release-Risk Veto Gate (`assurance-security-release-veto`)

## 1. Problem It Solves
Prevents exposed secrets, broken permission boundaries, prompt-injection exfiltration vectors (Simon Willison's Lethal Trifecta), and unapproved destructive/external capabilities from reaching release.

## 2. Intended Users
`Rakshak` (Assurance — Security & Release Risk), coordinating with `Kavach`/`Rudra` (Chaos) findings without sharing the producer's generation loop.

## 3. Inputs and Outputs
- **Inputs:** Frozen `Acceptance Criteria` on `.team/board.md`, raw code diffs, permission/sandbox configs, dependency manifests, untrusted-input parsers, and `Kavach`/`Rudra` red-team logs.
- **Outputs:** Structured security & release-risk verdict (`PASS` or `BLOCK (VETO)`) citing exact `file:line`, privilege boundary, and blast radius in `.team/inbox/rakshak.md` (and `.team/log.md` on veto).

## 4. Dependencies
- Deterministic static scanners/linters (e.g., `ruff`, `ast-grep`, `synap`, secret patterns) and optional `Shishya` local intern offload for config/manifest inventorying.

## 5. Permissions
- Read access to source code, configs, dependency diffs, logs, and `.team/board.md`.
- Write access restricted to `.team/inbox/rakshak.md`, `.team/log.md`, and `.agents/memory/rakshak.md`. Never installs packages, alters permissions, or executes external/destructive actions.

## 6. Risks
- **False-positive fatigue:** Overly noisy alerts can slow releases. Mitigation: require concrete `file:line` attack paths or violated OWASP/constitution invariants for every `BLOCK (VETO)`.
- **Prompt-injection exposure during audit:** Mitigation: treat all scraped/external text as untrusted data under strict quarantine.

## 7. How It Will Be Evaluated
- 0% of approved releases contain hardcoded secrets, unquarantined untrusted-input execution paths, or unblocked Lethal Trifecta exfiltration vectors.
- 100% of critical security failures trigger `BLOCK (VETO)` and `.team/log.md` documentation.
