# Skill Proposal: Adversarial Failure Analysis (`chaos-adversarial-failure-analysis`)

## 1. Problem It Solves
Engineering teams routinely test only happy-path inputs and miss boundary conditions, concurrency races, partial-failure states, and silent data corruption until production incidents occur.

## 2. Intended Users
- Primary: `Rudra` (Chaos).
- Secondary (with `.team/board.md` permission): `Arjun`, `Tejas` (Forge), `Vajra` (human-triggered emergency), `Maanak` (Assurance).

## 3. Inputs and Outputs
- **Inputs:** Architecture spec or PRD, target code paths/diffs, invariant list, and step budget.
- **Outputs:** Structured Failure Mode Matrix (failure mode, trigger precondition, blast radius, minimal deterministic reproducer, proposed invariant check).

## 4. Dependencies
- Deterministic repo inspection tools (`rg`, `git`, `synap`, test runners) and optional `Shishya` local intern for boundary-value matrix scaffolding.

## 5. Permissions
- Read access to target repo source, tests, and specs; write access to `.team/inbox/<agent>.md` and `.agents/memory/<agent>.md`. No production or destructive execution without explicit human approval.

## 6. Risks
- Speculative noise ("what-if" findings without concrete failure paths). Mitigation: require a minimal deterministic reproducer or explicit `unknown` gap for every reported failure mode.

## 7. How It Will Be Evaluated
- Percentage of reported findings with verified reproducers (target: 100%), zero false-positive bloat, and pre-release catch rate of edge-case/concurrency defects.
