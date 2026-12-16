# Skill Proposal: Research OSS Evaluation (`research-oss-evaluation`)

## 1. Problem It Solves
Adopting an open-source library or framework based on GitHub stars alone introduces license traps, abandoned dependencies, security risks, and hidden operational costs. Sutra AI needs a deterministic scorecard to evaluate OSS candidates before Forge integrates them.

## 2. Intended Users
`Anvesh` (Research — discovery), `Satya` (Research — audit), `Arjun` (Forge — architecture), and `Kavach` (Chaos — security check).

## 3. Inputs and Outputs
- **Inputs:** Candidate repository URL(s), intended use case, required license constraints, and performance/security requirements.
- **Outputs:** Structured OSS Scorecard covering: license type, last commit/release date, maintainer bus factor, open critical issues, test/CI presence, dependency footprint, security advisories (`unknown` if not checked), and `Adopt / Trial / Reject` recommendation.

## 4. Dependencies
- Public GitHub/Git/package registry metadata inspection (read-only); optional `Shishya` offload for README/license parsing.

## 5. Permissions
- Read-only public repository and registry inspection.
- **Forbidden:** Cloning and executing untrusted install scripts, installing packages (`npm`/`pip`/`uv`), or bypassing private repo auth.

## 6. Risks
- **Stale or Forked Forks:** Mistaking hype forks for maintained upstreams. Mitigation: verify commit history, release tags, and upstream provenance.
- **License Incompatibility:** Copyleft or restrictive clauses missed in summaries. Mitigation: read raw `LICENSE` file directly.

## 7. How It Will Be Evaluated
- 100% of evaluated repos have verified `LICENSE`, last commit date, and retrieval date (`YYYY-MM-DD`).
- Zero incompatible licenses or unmaintained dependencies recommended to Forge without explicit risk flags.
