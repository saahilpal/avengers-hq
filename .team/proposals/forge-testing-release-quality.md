# Skill Proposal: Testing, Performance & Release Quality (`forge-testing-release-quality`)

## 1. Problem It Solves
Eliminates "works on my machine" claims, untested edge cases, unmeasured performance regressions, and incomplete release artifacts.

## 2. Intended Users
- Primary: `Tejas` (Forge — Implementation, Testing, Performance, Release Prep).
- Secondary (with board permission): `Rudra` (Chaos), `Maanak` & `Rakshak` (Assurance), `Lipi` (Archive).

## 3. Inputs and Outputs
- **Inputs:** Implemented code changes, frozen acceptance criteria on `.team/board.md`, test suites, linters, and performance/observability requirements.
- **Outputs:** Fresh verification report (exact commands, exit codes, pass/fail counts, `file:line` references), benchmark/profiling deltas (or `unknown` if unmeasured), and release-readiness checklist.

## 4. Dependencies
- Project test runner, linter/typechecker, and optional profiler/browser verification tools (`playwright-cli`, `showboat`).

## 5. Permissions
- Read/write access to tests and release/verification logs within task scope.
- Execute local test/lint/build commands; no `--no-verify`, no direct push to `main`, no unapproved deploys.

## 6. Risks
- Reporting stale test runs after final edits or masking failures with mocked/filtered runs. Mitigation: require fresh post-edit command execution and explicit scope disclosure for any filtered/mocked tests.

## 7. How It Will Be Evaluated
- 100% of release-ready claims backed by fresh exit codes and observed test output in the same turn.
- Zero regressions or skipped/relaxed assertions hidden from `Assurance` (`Maanak`/`Rakshak`).
