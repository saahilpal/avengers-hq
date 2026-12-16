# Skill Proposal: Eval, `pass^k` Reliability & Anti-Reward-Hacking Gate (`assurance-eval-reliability-gate`)

## 1. Problem It Solves
Prevents unverified "all tests pass" claims, eval gaming, test tampering, uncalibrated LLM-as-a-judge loops, and flaky non-deterministic agent releases from shipping.

## 2. Intended Users
`Maanak` (Assurance — Evals & Reliability), with read-only visibility for `Vikram` and `Forge`/`Chaos` during remediation.

## 3. Inputs and Outputs
- **Inputs:** Frozen `Acceptance Criteria` on `.team/board.md`, raw test/eval runner logs, exit codes, error-analysis traces, `pass@k`/`pass^k` run outputs, and judge calibration metrics.
- **Outputs:** Structured reliability verdict (`PASS` or `BLOCK (VETO)`) with exact sample sizes, pass rates, failure modes, and anti-reward-hacking checks in `.team/inbox/maanak.md` (and `.team/log.md` on veto).

## 4. Dependencies
- Local test/eval runners (`pytest`, `ruff`, `synap`, or repo-specific eval harnesses) and optional `Shishya` local intern offload for mechanical trace clustering.

## 5. Permissions
- Read access to tests, eval datasets, raw logs, diffs, and `.team/board.md`.
- Write access restricted to `.team/inbox/maanak.md`, `.team/log.md`, and `.agents/memory/maanak.md`. Never edits tests or relaxes frozen acceptance criteria.

## 6. Risks
- **Expensive repeated `pass^k` runs:** Could inflate cloud token cost. Mitigation: run deterministic checks first, cap `k` per tier on `.team/board.md`, and use `Shishya` for trace triage.
- **Criteria drift during eval:** Mitigation: strictly compare against frozen `.team/board.md` criteria; log any needed scope change for human/Vikram approval rather than adjusting thresholds post-hoc.

## 7. How It Will Be Evaluated
- 100% of Tier 2/3 releases have fresh exit-code and `pass@1`/`pass^k` evidence attached.
- 100% detection of relaxed assertions, skipped tests, or uncalibrated LLM-judge-only approvals.
