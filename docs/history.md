# Project History (from git log)

- **Avengers HQ era (`2bf95d7`–`ed71df0`)**: Built an 18-Hero hierarchical runtime with UCB1 routing, Crawl4AI, AST repo map (`3d3ee45`), and 37+ skills. High complexity, hard to verify end-to-end.
- **Lean `workrig` reset (`9d7eb67`–`f7b65e3`)**: Rebuilt around a deterministic safety kernel: isolated git worktrees, `refs/workrig/pre/<run_id>` rollback, `env -i` secret stripping, SQLite WAL blackboard, `context_slice.py`, and `policy_hook.py`.
- **Hardening & skills (`ffcf9ed`–`2cbd113`)**: Added FTS5 BM25 skill selection, `rg` scout, CI repair loop, fail-closed R=1 review, and 14 specialized agents (`config/agents.toml`).
- **v2-harness scaffold (`54fe2bb`)**: Added `tools.py`, `mcp.py`, `evals.py`, `queue.py`, `roles.py`, `token_budget.py`, `skill_audit.py`, `improvements.py`, plus `AUDIT.md`/`RESEARCH.md`/`DESIGN.md`. Most modules were left disconnected from CLI/orchestrator.
- **Ollama & CLI wiring (uncommitted)**: Added `workrig/ollama.py`, hashline edits in `tools.py`, atomic `queue.py` claim, and `doctor`/`eval`/`queue` CLI commands.

## Unfinished / Failing
- Zero-edit (no-op) runs still return `PASSED` when existing tests pass.
- `orchestrator.py` (>750 LOC) and `runner.py` (>490 LOC) exceed 400-LOC limit.
- `evals/tasks.json` lacks task-specific acceptance checks (only runs generic `unittest`).
- Unreachable modules (`mcp.py`, `improvements.py`) and 14 agents/37 skills lack ablation proof.
- `internet_access = true` default in `config/agents.toml` forces `codex` into `danger-full-access`.
