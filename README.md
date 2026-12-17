# workrig

Lean, deterministic-first personal multi-agent coding harness for `agy` (Antigravity CLI), `claude` (Claude Code), and `codex` (Codex CLI).

## Quickstart

```bash
# Optional: symlink ~/.local/bin/workrig
./install.sh

# Run a goal in an isolated git worktree
./bin/workrig run "Add subtract(a, b) to app.py and unit tests"

# Print the 60-second briefing for the latest (or specific) run
./bin/workrig status [run_id]

# Restore pre-run git state, remove worktrees, and kill -pgid child processes
./bin/workrig rollback <run_id>

# Manage delta lessons (.workrig/lessons.jsonl + SQLite FTS5 BM25 cache)
./bin/workrig lessons [list|add|prune|promote <id>]
```

## Architecture

- **4 CLI Commands:** `run`, `status`, `rollback`, `lessons` ([`bin/workrig`](bin/workrig), [`workrig/cli.py`](workrig/cli.py))
- **Customization Surface:**
  1. [`AGENTS.md`](AGENTS.md) (≤80 lines: commands + invariants only)
  2. [`config/model_routes.toml`](config/model_routes.toml) (tier → CLI, `heavy`/`minimal` mode, timeout/turn cap, reasoning effort)
  3. [`workrig/context_slice.py`](workrig/context_slice.py) (`rg` + `ast-grep` + `ast` → 150–400 line context slices)
  4. [`config/policy.toml`](config/policy.toml) (4-tier autonomy ladder, blast-radius caps, secret-stripping env policy)
  5. `.workrig/lessons.jsonl` + SQLite FTS5 cache + 3 focused playbooks (`skills/tdd-blueprint`, `skills/debugging`, `skills/review-diff`)
- **Deterministic Enforcement:**
  - Native OS sandboxes (`agy --sandbox`, `codex exec -s workspace-write`, Claude `PreToolUse` `exit 2`)
  - CLI-agnostic post-turn git-diff gate (`max_files`, `max_loc_delta`, `>30%` net deletion, new lockfiles, protected pre-existing tests)
  - `env -i` secret stripping while preserving native CLI auth
  - Cold-restart cascade (`fast` → `frontier`) + optional `R=1` diff-only cross-model review (`--review`)
  - Immutable `refs/workrig/pre/<run_id>` rollback + per-turn `GIT_INDEX_FILE` shadow snapshots + `-pgid` process-group termination

## Verification

```bash
ruff check .
python3 -m unittest discover -s tests -v
```
