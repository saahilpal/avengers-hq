# Avengers HQ — Ground-Truth Audit (`docs/AUDIT.md`)

Audited on `feat/team-runtime-v3` (from `main` @ `48ed60d`) in a clean temporary Git repository (`/tmp/avengers-audit-*`) with `app.py` and `test_app.py`.

## Summary Scorecard
- **WORKS:** `assemble`, `status`, `boot`, `doctor`, `board` (CAS + `flock` + DAG `ready`), `memory` (SQLite + markdown compile + decay/prune), `skill list/enable/disable/audit`, `wire`, `intern` (Ollama `qwen3.5:9b-nvfp4` @ 4.3 tok/s), `audit`, `freeze-tests`, `de-slop`, `detach`.
- **PARTIAL:** `map` (creates untracked `.synap/` not in `.git/info/exclude`), `inbox` (Maildir works, but lacks typed message schema, orchestrator delivery, and Fury escalation), `spawn`/`merge`/`gate` (worktree + `killpg` + loop breaker work, but `merge` fails on 0-commit branches, no structured assignment contract, no fresh-context Hero reviewer), `verify` (misses `test_*.py` if `pytest.ini`/`pyproject.toml` absent), `evolve` (only static ToxicSkills scan + hash check; no log analysis, tuning/held-out evals, or auto-revert).
- **FAKE (Markdown-only or stubbed):** `run` (hardcodes 1-node `thor` stub; does not run intake, sizing, kickoff meeting, research, parallel inbox/work, independent review, debrief/log, or Fury report), `skill eval` (returns static `{"min_uplift_pp": 5.0}` without running any eval), **Meetings** (no code), **MCP/Tool routing** (no code), **Crawl4AI research pipeline** (no code).

---

## Command-by-Command Evidence

| Feature / Command | Status | Evidence (Throwaway Repo Run) |
| :--- | :--- | :--- |
| `avengers assemble` | **WORKS** | `rc=0`. Created `.hq/`, `.agents/skills/` symlinks, `.claude/agents/` (18 Heroes), adapters, hooks, and `.git/info/exclude`. |
| `avengers status` | **WORKS** | `rc=0`. Reported `.hq/`, symlinks, hooks, and `ollama` path. |
| `avengers boot` | **WORKS** | `rc=0`. Ran `hooks/session-start.sh fury`, printed board/memory/Jarvis-Lite status. |
| `avengers doctor` | **WORKS** | `rc=0`. Checked 12 binaries, 7 runtime integrations, and `jarvis-lite.py --check`. |
| `avengers map` | **PARTIAL** | `rc=0` via fallback `git ls-files`, **but** `synap skeleton .` failed (`Error: File not found: .`) and left untracked `.synap/` in repo, breaking `git status` and `merge`. |
| `avengers board` (`list/add/ready/done`) | **WORKS** | `rc=0`. Returned SHA-256 hashes, `flock` CAS, and `ready: ["T-1"]`. |
| `avengers inbox` (`send/list/ack`) | **PARTIAL** | `rc=0`. Maildir `tmp/new/cur` atomic delivery works, **but** no typed schema (`ask/answer/handoff/blocker/disagree/status`), no reply tracking, no orchestrator delivery, no blocker escalation. |
| `avengers memory` (`add/list/correct/prune`) | **WORKS** | `rc=0`. Stored in `coala_memory.db` (`anchor_commit: 91de55e`), decremented `0.8 -> 0.6` on `correct`, compiled `.hq/memory/thor.md`. |
| `avengers skill` (`list/enable/disable/audit`) | **WORKS** | `rc=0`. Listed 15 skills, computed SHA-256 tree hashes, linted frontmatter/lines. |
| `avengers skill eval <name>` | **FAKE** | `rc=0`, returned `{"skill": "python-craft", "min_uplift_pp": 5.0}`. Runs zero tasks or comparisons. |
| `avengers wire ollama` | **WORKS** | `rc=0`. Wrote `~/.config/avengers/wire.json` (`qwen3.5:9b-nvfp4`). |
| `avengers intern "Reply with OK only."` | **WORKS** | `rc=0`. Output: `[Jarvis-Lite | model=qwen3.5:9b-nvfp4 | 4.3 tok/s]\nOK`. |
| `avengers audit` | **WORKS** | `rc=0`. Scanned MCP & sensitive files (`findings: [], count: 0`). |
| `avengers freeze-tests` & `verify` | **PARTIAL** | `rc=0`. `freeze-tests` hashed `test_app.py`; `verify` checked frozen hash + test ratchet, **but** reported `No project test runner detected` because `pytest.ini`/`pyproject.toml` was absent despite `test_app.py`. |
| `avengers de-slop` | **WORKS** | `rc=0`. AST + markdown scan returned `slop_count: 0`. |
| `avengers evolve` | **PARTIAL** | `rc=0` (`proposals_scanned: 29, locked_tests: 0`). Only scans `.team/proposals/` for toxic patterns; does not analyze logs, propose changes, run tuning/held-out evals, or revert. |
| `avengers run "<mission>"` | **FAKE** | `rc=1` (`ASSURANCE_VETO` due to `.synap/`). Even on clean tree, `mission.py` hardcodes a 1-node `thor` stub with no intake, sizing, kickoff meeting, research, parallel inbox, independent review, or Fury report. |
| `avengers spawn` / `merge` / `reap` / `gate` | **PARTIAL** | `spawn` (`rc=0`, `port: 8100`, `output: ["1"]`) & `reap` (`rc=0`) work. `merge` (`rc=1`, `COMMIT_FAILED`) & `gate` (`rc=1`) fail when worker branch has no new commits or `.synap/` is untracked. No assignment contract validation. |
| `avengers detach` | **WORKS** | `rc=0`. Removed adapters, hooks, symlinks, `.claude/agents/`, preserved `.hq/`. Left `?? .synap/` from `map`. |
| Meetings / MCP / Crawl4AI | **FAKE / MISSING** | No runtime code exists for chaired meetings, MCP inventory/on-demand loading/retries, or Crawl4AI research. |
