# Skill Proposal: Security & Privacy Threat Modelling (`chaos-security-threat-modelling`)

## 1. Problem It Solves
Ad-hoc security reviews miss systemic trust-boundary flaws—especially untrusted-input / prompt-injection paths, privilege escalation, secret leaks, and privacy over-collection—until after implementation.

## 2. Intended Users
- Primary: `Kavach` (Chaos).
- Secondary (with `.team/board.md` permission): `Rakshak` (Assurance), `Arjun` (Forge), `Vajra` (human-triggered emergency).

## 3. Inputs and Outputs
- **Inputs:** System architecture, data-flow/trust-boundary map, auth/permission model, external/untrusted input surfaces, and dependency manifest.
- **Outputs:** Threat Model Document (assets, trust boundaries, STRIDE + agentic prompt-injection abuse cases, severity ranking, concrete mitigations, and verification checks).

## 4. Dependencies
- Deterministic config/manifest inspection (`rg`, `git`) and optional `Shishya` local intern for dependency/surface inventory formatting.

## 5. Permissions
- Read access to target repo architecture, code, and configs; write access to `.team/inbox/<agent>.md` and `.agents/memory/<agent>.md`. Strictly forbidden from running external offensive scans or exposing secrets.

## 6. Risks
- Checkbox threat modelling that ignores real attacker incentives or agentic tool-use boundaries. Mitigation: mandatory untrusted-input quarantine check and concrete exploit-precondition mapping.

## 7. How It Will Be Evaluated
- 100% coverage of trust boundaries and untrusted-input paths in reviewed designs, actionable mitigation specs, and zero critical security escapes to Assurance/release.
