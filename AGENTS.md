# workrig

Lean, deterministic-first personal multi-agent coding harness for `agy`, `claude`, and `codex`.

## Commands
- `workrig run "<goal>" [--mode auto|heavy|minimal] [--sandbox seatbelt|microvm] [--cli auto|agy|claude|codex] [--review]`
- `workrig status [run_id]`
- `workrig rollback <run_id>`
- `workrig lessons [list|add|prune|promote <id>]`
- Tests: `python3 -m unittest discover -s tests`
- Lint: `ruff check .`

## Invariants
- Keep code writes single-threaded inside isolated `.worktrees/<run_id>-<subtask_id>` branches.
- Never modify pre-existing git-tracked test files; emit `ESCALATE_BROKEN_TEST` if a test is invalid.
- Never commit `.env*`, `.workrig/`, or `.worktrees/`.
- Enforce blast-radius caps, secret stripping (`env -i`), and `refs/workrig/pre/<run_id>` rollback deterministically outside the LLM.
