# Architecture Decisions (Weighted Matrix)

Weights: Reliability (x2), Correctness (x2), Security (x2), Token Cost (x1), Latency (x1), Size (x1), Maintainability (x1), Testability (x1), Evidence Fit (x1). Max = 60.

## 1. Run Lifecycle & Termination
**Root cause**: `orchestrate_run` lacks `try/finally` terminal-state enforcement and `cli.py` lets `rollback_run` raise uncaught `ValueError`. Also `orchestrator.py` is >750 LOC.
- **A (Keep & patch in-place)**: Rel=3, Cor=3, Sec=4, Tok=4, Lat=4, Size=2, Maint=2, Test=3, Fit=3 -> **36/60**
- **B (Split lifecycle + guaranteed `try/finally` terminal state + clean CLI errors)**: Rel=5, Cor=5, Sec=5, Tok=4, Lat=4, Size=5, Maint=5, Test=5, Fit=5 -> **58/60 (WINNER)**
- **C (External durable workflow daemon e.g. Temporal)**: Rel=5, Cor=4, Sec=4, Tok=3, Lat=2, Size=1, Maint=2, Test=2, Fit=2 -> **38/60**
*Why runner-up lost*: External daemon adds heavy ops/dependency overhead for a local CLI with SQLite WAL already in place.
*Reversal*: Multi-host distributed execution becomes a requirement.

## 2. Verification & No-Op Prevention
**Root cause**: `orchestrate_run` marks `PASSED` when existing tests pass even if 0 files changed, and `evals/tasks.json` only checks generic `unittest`.
- **A (Keep generic `unittest` only)**: Rel=1, Cor=1, Sec=4, Tok=4, Lat=4, Size=5, Maint=4, Test=3, Fit=1 -> **33/60**
- **B (`NO_CHANGE` gate on 0-file diff + task-specific acceptance checks)**: Rel=5, Cor=5, Sec=5, Tok=4, Lat=4, Size=4, Maint=5, Test=5, Fit=5 -> **57/60 (WINNER)**
- **C (LLM-as-judge verification)**: Rel=2, Cor=2, Sec=3, Tok=1, Lat=2, Size=3, Maint=3, Test=2, Fit=2 -> **27/60**
*Why runner-up lost*: LLM-as-judge is non-deterministic and expensive compared to deterministic test/check assertions.
*Reversal*: Non-code tasks with no deterministic oracle.

## 3. Agent Topology & Dead-Code Pruning
**Root cause**: `mcp.py` and `improvements.py` are unreachable scaffolds ("trash/dead weight"); `internet_access` defaults to `True` on all agents, forcing `codex` into `danger-full-access`.
- **A (Keep all scaffolds + 14 internet-enabled agents)**: Rel=2, Cor=3, Sec=1, Tok=2, Lat=3, Size=2, Maint=2, Test=2, Fit=1 -> **24/60**
- **B (Single-worker default + optional R=1 critic + `contrib/` archive for unused scaffolds + safe `internet=False` default)**: Rel=5, Cor=5, Sec=5, Tok=5, Lat=4, Size=5, Maint=5, Test=5, Fit=5 -> **59/60 (WINNER)**
- **C (Autonomous multi-agent swarm)**: Rel=2, Cor=2, Sec=2, Tok=1, Lat=1, Size=2, Maint=2, Test=2, Fit=1 -> **21/60**
*Why runner-up lost*: Keeping unused scaffolds bloats surface area without benchmark lift; `internet=True` default widens the RCE blast radius.
*Reversal*: Measured 10-task benchmark shows a deleted component improves pass rate.

## 4. Tool & Edit Layer
**Root cause**: Raw shell/whole-file edits fail on whitespace drift and risk path/symlink/metacharacter escapes.
- **A (CLI-only subprocesses, no internal tool layer)**: Rel=3, Cor=3, Sec=3, Tok=3, Lat=4, Size=4, Maint=3, Test=3, Fit=3 -> **38/60**
- **B (Typed `ToolRegistry` + `hashline_edit` + `ollama` provider + symlink/metacharacter/protected-test guards)**: Rel=5, Cor=5, Sec=5, Tok=4, Lat=4, Size=4, Maint=4, Test=5, Fit=5 -> **56/60 (WINNER)**
- **C (Full MCP runtime for all tools)**: Rel=3, Cor=4, Sec=2, Tok=3, Lat=3, Size=2, Maint=2, Test=3, Fit=2 -> **33/60**
*Why runner-up lost*: CLI-only lacks normalized provider token usage and hashline protection; full MCP adds unvetted supply-chain surface.
*Reversal*: Local CLI adapters expose native normalized usage and hashline edits.
