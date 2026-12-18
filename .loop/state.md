# Loop State

- **Current Phase**: Step 1–2 (Lock Step-1 contract tests + Primary Research)
- **Current Objective**: Lock Step-1 characterization & defect-regression tests, create `scripts/gate.sh`, and produce `docs/research.md` + `docs/decisions.md`.
- **Hypotheses**:
  1. Requiring non-empty verified diff (`files > 0`) + task-specific acceptance checks eliminates false-positive no-op passes.
  2. Splitting `orchestrator.py` and `runner.py` below 400 LOC/file and 50 LOC/fn improves testability and isolates termination guarantees.
  3. Defaulting `internet_access = false` and removing/archiving unproven agents/skills reduces prompt bloat and trust-boundary exposure.
- **In Flight**: Step 1 contract tests & gate script.
