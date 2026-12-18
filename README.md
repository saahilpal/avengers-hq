# workrig

**A deterministic-first coding-agent harness for `agy`, `codex`, `claude`, and local `ollama`.**

`workrig` wraps coding agents in isolated Git worktrees with strict policy gates, blast-radius caps, real verification, and instant rollback—so agents can make real repository changes without leaking secrets, mutating pre-existing tests, or leaving broken state behind.

Zero third-party runtime dependencies. Python 3.12+ standard library + SQLite WAL + Git.

---

## How It Works

```mermaid
flowchart LR
    G["Goal"] --> R["Route Agent + Context Slice (150-400 LOC)"]
    R --> W["Isolated Git Worktree (.worktrees/)"]
    W --> C["Cascade: fast -> frontier (or local ollama)"]
    C --> P["PreToolUse + Post-Turn Diff Gate"]
    P --> V["Deterministic Verify (ruff + tests + CI repair)"]
    V --> RV["Optional R=1 Diff-Only Review"]
    RV --> D{"Passed?"}
    D -- Yes --> M["Ready to Merge"]
    D -- No / Blocked --> RB["PAUSED (receipt) or Rollback (refs/workrig/pre/*)"]
```

1. **Deterministic Routing & Bounded Context:** Selects a specialist from [config/agents.toml](config/agents.toml), retrieves up to 3 relevant playbooks from 48 local `skills/*/SKILL.md` files via FTS5 BM25, and builds a 150–400 line context slice (`rg` + `ast-grep` + Python `ast`) within a strict token budget.
2. **Worktree & Env Isolation:** Creates `.worktrees/<run_id>-<subtask_id>` with `core.hooksPath=/dev/null`, strips untrusted repo configs (`.claude`, `.codex`, `.cursor`, `.mcp.json`), and scrubs secrets (`AWS_*`, `*_TOKEN`, `*_SECRET`, `DATABASE_URL`, etc.) from child environments.
3. **Policy & Blast-Radius Enforcement:** Blocks path escapes, symlinks, credential reads, dangerous git/shell commands, and edits/renames of pre-existing test files. Pauses for a single-use SHA-256 receipt if diffs exceed `max_files`, `max_loc_delta`, `max_net_delete_pct`, or touch lockfiles.
4. **Local Ollama Tool-Calling:** Runs local models (e.g. `qwen3.5:9b-nvfp4`) through a typed `ToolRegistry` with content-hash (`hashline`) edits, circuit breakers, and exact provider token telemetry.
5. **Deterministic Verification & Rollback:** Runs `ruff` and `unittest` outside the LLM with bounded CI repair retries, optional `R=1` cross-model diff review (`--review`), and immutable `refs/workrig/pre/<run_id>` rollback + `-pgid` process cleanup.

---

## Quickstart

```bash
# Install `workrig` into ~/.local/bin (or run ./bin/workrig directly)
./install.sh

# Check local CLIs, Ollama models, skills, and blackboard health
workrig doctor

# Run a task in an isolated worktree (use --cli ollama for local free inference)
workrig run "Add subtract(a, b) to app.py with unit tests" --cli ollama

# Inspect the 60-second run briefing
workrig status

# Run the versioned eval suite with task-specific acceptance checks
workrig eval --cli ollama --limit 3

# Roll back any run cleanly to its pre-run ref
workrig rollback <run_id>
```

---

## CLI Commands

| Command | Purpose |
|---|---|
| `workrig run "<goal>"` | Execute a goal in an isolated worktree (`--cli`, `--agent`, `--mode`, `--sandbox`, `--review`, `--no-internet`) |
| `workrig status [run_id]` | Print the 60-second briefing, verify output, spend, and event count |
| `workrig rollback <run_id>` | Kill process group, remove worktrees, and restore `refs/workrig/pre/<run_id>` |
| `workrig resume <run_id> --receipt <id>` | Consume a single-use approval receipt and re-verify a `PAUSED` run |
| `workrig parallel <spec.json>` | Run disjoint subtasks in parallel worktrees with overlap detection and merge verification |
| `workrig doctor` | Inspect available CLIs, reachable Ollama models, skill audits, and DB state |
| `workrig eval` | Run tasks from [evals/tasks.json](evals/tasks.json) in isolated temp repos (`--cli`, `--category`, `--limit`, `--dry-run`) |
| `workrig queue [list\|enqueue\|run-next]` | Manage the SQLite-backed durable local task queue |
| `workrig agents [list\|info <name>]` | Inspect the 14 configured domain agents |
| `workrig lessons [list\|add\|prune\|promote]` | Manage `.workrig/lessons.jsonl` failure/success memory |

---

## Safety & Architecture Guarantees

| Guarantee | Mechanism |
|---|---|
| **Untrusted repo isolation** | Loads [config/policy.toml](config/policy.toml), [config/model_routes.toml](config/model_routes.toml), and [config/agents.toml](config/agents.toml) from `workrig` home only unless `WORKRIG_TRUST_REPO_CONFIG=1` |
| **No-op rejection** | Runs that make 0 real file changes return `NO_CHANGE` instead of false `PASSED` |
| **Terminal-state guarantee** | Crashes/exceptions in orchestration always persist `FAILED` in `.workrig/blackboard.db` |
| **Atomic spend & queue** | SQLite WAL `add_run_spend` and `BEGIN IMMEDIATE` queue claims prevent parallel race conditions |
| **Provider vs. heuristic labels** | Every attempt logs `measurement_source` (`provider` for Ollama, `heuristic` where external CLIs omit usage) |

---

## Verification & Docs

```bash
./scripts/gate.sh --quick   # unittest + ruff + mypy + <=400 LOC / <=45 stmts-per-fn check
```

- [DESIGN.md](DESIGN.md) — Harness architecture, workflow, and token-efficiency design
- [AUDIT.md](AUDIT.md) — Phase 0 baseline audit and ranked weaknesses
- [BENCHMARK_REPORT.md](BENCHMARK_REPORT.md) — Baseline and synthetic overhead measurements
- [ROADMAP.md](ROADMAP.md) — 90-day prioritized roadmap
- [SKILLS_REGISTRY.md](SKILLS_REGISTRY.md) & [SECURITY.md](SECURITY.md) — Skill provenance gate and vulnerability reporting
