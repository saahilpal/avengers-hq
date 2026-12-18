# workrig

Safe, measurable coding-agent runs in isolated Git worktrees—with deterministic
policy gates, rollback, and verification around `agy`, `claude`, or `codex`.

Workrig is for developers who want agents to make real repository changes without
giving up reviewable diffs, secret hygiene, or a recoverable failure path.

## Quickstart

```bash
# Optional: symlink ~/.local/bin/workrig
./install.sh

# Run a goal in an isolated Git worktree
./bin/workrig run "Add subtract(a, b) to app.py and unit tests" --agent auto

# List the configured domain agents
./bin/workrig agents list

# Print the 60-second briefing for the latest (or specific) run
./bin/workrig status [run_id]

# Restore pre-run git state, remove worktrees, and kill -pgid child processes
./bin/workrig rollback <run_id>

# Manage delta lessons (.workrig/lessons.jsonl + SQLite FTS5 BM25 cache)
./bin/workrig lessons [list|add|prune|promote <id>]
```

## Architecture

```text
goal → deterministic route + bounded context → model worker
     → policy/diff gate → lint + tests → optional one-shot review
     → PASSED / PAUSED / rollback
```

The default path is one worker. Parallel mode is opt-in and requires disjoint file
ownership. Every model attempt is recorded with an explicit provider-vs-heuristic
usage source in the local SQLite blackboard.

- **10 CLI Commands:** `run`, `status`, `rollback`, `resume`, `parallel`, `lessons`, `agents`, `doctor`, `eval`, `queue` ([`bin/workrig`](bin/workrig), [`workrig/cli.py`](workrig/cli.py))
- **Customization Surface:**
  1. [`AGENTS.md`](AGENTS.md) (≤80 lines: commands + invariants only)
  2. [`config/model_routes.toml`](config/model_routes.toml) (tier → CLI, `heavy`/`minimal` mode, timeout/turn cap, reasoning effort)
  3. [`workrig/context_slice.py`](workrig/context_slice.py) (`rg` + `ast-grep` + `ast` → 150–400 line context slices)
  4. [`config/policy.toml`](config/policy.toml) (4-tier autonomy ladder, blast-radius caps, secret-stripping env policy)
  5. `.workrig/lessons.jsonl` + SQLite FTS5 cache + up to 3 lazy-loaded playbooks selected from 36 local `skills/*/SKILL.md` files
- **Deterministic Enforcement:**
  - Native OS sandboxes (`agy --sandbox`, `codex exec -s workspace-write`, Claude `PreToolUse` `exit 2`)
  - CLI-agnostic post-turn git-diff gate (`max_files`, `max_loc_delta`, `>30%` net deletion, new lockfiles, protected pre-existing tests)
  - `env -i` secret stripping while preserving native CLI auth
  - Cold-restart cascade (`fast` → `frontier`) + optional `R=1` diff-only cross-model review (`--review`)
  - Immutable `refs/workrig/pre/<run_id>` rollback + per-turn `GIT_INDEX_FILE` shadow snapshots + `-pgid` process-group termination

## Why workrig

| Guarantee | How it works |
|---|---|
| Small diffs | Context slices, protected-test snapshots, and blast-radius caps |
| Recoverable runs | Isolated worktrees, immutable pre-run refs, shadow snapshots, process cleanup |
| Lower token waste | Deterministic routing, FTS5 skill retrieval, bounded context, fast→frontier cascade |
| Evidence, not vibes | Fresh Ruff/tests, scorecards, lifecycle events, and optional diff-only review |

Current benchmark baseline and measurement caveats are in [`AUDIT.md`](AUDIT.md).
The project does not claim real-provider success or billing numbers until a provider
usage adapter and fixture eval corpus are enabled.

## Flagship demos

- **Safe feature:** add a function and tests while workrig limits the diff and runs
  verification in an isolated worktree.
- **Recoverable failure:** let a run hit a policy or test failure, inspect the event
  trail, then roll back to the immutable pre-run ref.
- **Parallel review:** split genuinely disjoint work, merge only after ownership and
  deterministic verification checks, then request one diff-only critic.

The reproducible 90-day plan is in [`ROADMAP.md`](ROADMAP.md).

## Contributing and security

Read [`CONTRIBUTING.md`](CONTRIBUTING.md) before opening a change. Report
vulnerabilities privately using [`SECURITY.md`](SECURITY.md). Skills are reviewed
and registered in [`SKILLS_REGISTRY.md`](SKILLS_REGISTRY.md); popularity alone is
not an approval signal.

## Verification

```bash
ruff check .
python3 -m unittest discover -s tests -v
```
