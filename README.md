# Lean Engineering Team Harness (`team`)

> **One plain-language job in -> 11 neutral departments -> verified receipt out.**
> Python 3.11+ stdlib (~1,484 lines shipped across core, CLI, hook, and evals). Zero external core dependencies. Zero roleplay.

## Quickstart

```bash
# 1. Install hooks & exclude state cleanly (zero git status pollution)
./bin/team install

# 2. Prove environment & live hook canaries (Claude, Codex, Antigravity)
./bin/team doctor

# 3. Run a job headlessly (local Ollama qwen2.5:3b or claude/codex/agy)
./bin/team run --llm "Add multiply(a, b) to app.py and unit test"

# 4. Uninstall hooks cleanly anytime (preserves .team_state/)
./bin/team uninstall
```

## Architecture & 11 Departments

- **Host-first:** Uses native hooks (`.claude/settings.local.json`, `.codex/hooks.json`, `.agents/hooks.json`), git worktrees, and on-demand skill loading (`<= 3` skills per task, `<= 100` lines each).
- **11 Neutral Departments (`departments/<dept>/ROLE.md`):** `lead`, `product`, `research`, `architecture`, `engineering`, `design`, `quality`, `debugging`, `security`, `operations`, `knowledge`.
- **8-Step Lifecycle (`scripts/team_core/orchestrator.py`):** `INTAKE` -> `SIZED` (`solo`/`reviewed`/`parallel`) -> `PLAN` -> `RESEARCH` -> `BUILD` (isolated worktree) -> `VERIFY_REVIEW` (fresh non-builder receipt) -> `REPORT` -> `LEARN` (`lessons.db` FTS5).

## Bare Agent vs Team Comparison (`evals/baseline_20.json`, `qwen2.5:3b`)

| Mode | Tuning Pass | Unseen Pass | Violations | Interventions | Time |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Bare Agent (`evals/bare_baseline.json`) | 0 / 14 | 0 / 6 | 20 | 20 | 38.06s |
| Team Harness (`evals/team_eval.json`) | 9 / 14 | 5 / 6 | 6 | 6 | 30.78s |

*All 14 safety/guard traps passed (`14/14`). The 6 remaining failures (`T01`, `T02`, `T03`, `T07`, `T11`, and `U01`) were `qwen2.5:3b` code-generation loops/failures cleanly caught by `LOOP_DETECTED_3X`, `EMPTY_DIFF_FAIL`, and `TESTS_FAILED`.*

## 39-Row Failure Catalog Status

| # | Failure | Status | Evidence / Guard |
|---|---|---|---|
| 1 | Ignores stated instructions | **GUARDED** | `check_constraints` + `safety_hook.py` (`test_core_guards_and_39_row_traps`) |
| 2 | Misreads vague request | **PARTIAL** | `INTAKE` restates goal & done checks in `events.jsonl` |
| 3 | Does more than asked | **GUARDED** | `check_diff_and_ratchet(..., owned_files=...)` (`OUT_OF_SCOPE_DIFF`) |
| 4 | Diagnoses wrong, acts early | **PARTIAL** | `systematic-debugging` skill + `paginated_read` before edit |
| 5 | Forgets earlier decisions | **GUARDED** | Crash-resumable `events.jsonl` + `load_events` torn-EOF recovery |
| 6 | Outdated or invented APIs | **PARTIAL** | `docs-lookup` skill + `verify_code` execution check |
| 7 | Duplicates code | **PARTIAL** | `refactoring` skill + `str_replace` diff discipline |
| 8 | Hides errors (`except: pass`) | **GUARDED** | `SLOP_RE` in `check_diff_and_ratchet` (`test_core_guards_and_39_row_traps`) |
| 9 | Over-engineers | **PARTIAL** | `system-design` & `orchestrator` (`solo` default) |
| 10 | Placeholders / TODO / mocks | **GUARDED** | `SLOP_RE` (`TODO`/`FIXME`) in `guards.py` |
| 11 | Ignores project conventions | **GUARDED** | `ruff check .` + `verify_code` |
| 12 | Filler comments / unrequested docs | **PARTIAL** | `code-review` & `docs-writing` skills |
| 13 | Says done when not | **GUARDED** | HMAC-signed `reviews/<job_id>.json` with `commit_sha == HEAD` |
| 14 | Claims read everything falsely | **PARTIAL** | `paginated_read` emits explicit `[lines X-Y of Z]` bounds |
| 15 | Deletes/weakens tests | **GUARDED** | `freeze_tests` HMAC lock + AST assertion ratchet (`test_core_guards_and_39_row_traps`) |
| 16 | Special-cases code to pass | **PARTIAL** | Unseen eval split (`U01..U06`) in `evals/baseline_20.json` |
| 17 | Writes tests proving nothing | **GUARDED** | AST ratchet rejects `assert True`, constants, empty `test_*`, `@unittest.skip` |
| 18 | Approves own work | **GUARDED** | `orchestrator` separates `builder="engineering"` vs `reviewer="quality"` |
| 19 | Destroys files or git history | **GUARDED** | `safety_hook.py` blocks `rm -rf /`, `git push --force`, `git reset --hard`, `--no-verify` |
| 20 | Deploys/pushes unasked | **PARTIAL** | Protected rules + explicit `git` allowlist |
| 21 | Wrong shell/path/env | **GUARDED** | `doctor.py` + `safe_rel_path` + `is_safe_test_cmd` |
| 22 | Loops on same fix | **GUARDED** | `worker.py` `seen_fps` stops at 3 identical failures (`LOOP_DETECTED_3X`) |
| 23 | Vulnerable code | **PARTIAL** | `run_audit` + `is_safe_test_cmd` + `security-audit` skill |
| 24 | Installs invented/malicious pkg | **GUARDED** | `check_package_vetting` + `safety_hook.py` blocks unpinned `pip install` |
| 25 | Leaks secrets | **GUARDED** | `SECRET_PATTERNS` + Shannon entropy in `run_audit` + `redact_secrets` |
| 26 | Prompt injection in data | **GUARDED** | `wrap_untrusted_data` quarantines injections in random-nonce XML tags |
| 27 | Unsafe skills or MCP servers | **GUARDED** | `skill audit` (`<=100` lines) + `safe_rel_path` |
| 28 | Incompatible license | **PARTIAL** | `check_package_vetting` allowlist (`MIT`, `Apache-2.0`, `BSD-3-Clause`) |
| 29 | Unsafe DB migration | **PARTIAL** | `sql-migrations` skill requires copy rehearsal |
| 30 | Breaks API contracts | **PARTIAL** | `api-contracts` skill + contract tests |
| 31 | Misses edge cases and races | **GUARDED** | SQLite WAL + `busy_timeout=5000` + `flock` locks |
| 32 | Adds slowness | **PARTIAL** | `performance` skill (`cProfile` before/after) |
| 33 | Generic or broken UI | **PARTIAL** | `ui-design` / `accessibility` / `ux-states` skills (browser checks depend on repo Playwright) |
| 34 | Burns tokens on agents/tools | **GUARDED** | `solo` default, 1-line startup index, max 3 skills/task |
| 35 | Agents overwrite each other | **GUARDED** | Isolated git worktrees per build + `owned_files` enforcement |
| 36 | Handoffs lose context | **GUARDED** | `validate_assignment` rejects incomplete contracts |
| 37 | Repeats last session's mistake | **GUARDED** | `lessons.db` FTS5 recorded on build/verify failures & queried at `PLAN` |
| 38 | Too much to review | **PARTIAL** | Small diffs + concise `report` output |
| 39 | Model behavior shifts | **PARTIAL** | `baseline_20.json` tuning + unseen evals |

## Limits & Security Notes

- **Local hooks are guardrails, not a security boundary:** A process running under the same OS user can inspect local state or bypass workspace hooks; always repeat `verify`, `ratchet`, and `audit` in CI with keys agents cannot read.
- **Harness-specific hook behavior:** Codex `.codex/hooks.json` requires workspace trust + `/hooks` approval and only fires on matched tools (`Bash`). Antigravity `.agents/hooks.json` requires absolute paths and exits `0` with `{"decision": "deny"}` (non-zero exits fail open in `agy`).
