# Known Problems & Defects

1. **No-op runs pass**: `orchestrate_run` marks `status="PASSED"` when 0 files changed if existing tests pass.
2. **Unhandled unknown rollback**: `workrig rollback <unknown>` raises an uncaught `ValueError` traceback instead of a clean error + exit 1.
3. **No terminal-state guarantee**: Unhandled exceptions in `orchestrate_run` leave `runs.status = 'RUNNING'` forever.
4. **File/function size violations**: `orchestrator.py` (>750 LOC) and `runner.py` (>490 LOC) exceed 400 LOC; multiple functions exceed 50 LOC.
5. **Unreachable modules**: `mcp.py` and `improvements.py` have no CLI/orchestrator entry point.
6. **Over-broad default internet access**: `config/agents.toml` sets `internet_access = true` on all 14 agents, forcing `codex` into `danger-full-access`.
7. **Generic eval checks**: `evals/tasks.json` only checks `"tests"` (`unittest discover`), not task-specific acceptance assertions.
8. **Unproven 14-agent / 37-skill sprawl**: No ablation shows 14 agents or 37 skills outperform a lean core.
9. **MCP command/timeout hardening**: `mcp.py` needs explicit timeout & error normalization tests.
10. **Docs-code drift**: `README.md`, `ROADMAP.md`, and `docs/*` must stay synced with actual CLI commands.
