# Avengers HQ v3 — System Design (`docs/DESIGN.md`)

**Goal:** Turn Avengers HQ from markdown-only rules into a code-enforced, resumable, multi-Hero engineering runtime with Python 3 stdlib core (`scripts/avengers_core/`) and optional `crawl4ai==0.9.6` research plugin.

---

## 1. Module Map (`scripts/avengers_core/`)
| Module | Responsibility |
| :--- | :--- |
| `contracts.py` | `ToolResult`, `AssignmentContract` validation, `MessageEnvelope` schema, secret redaction, head/tail truncation |
| `events.py` | Append-only `events.jsonl` (`flock` + `os.fsync`), deterministic stage state machine & crash/reset resume |
| `board_cas.py` | `flock` + SHA-256 CAS `board.md` (`list/hash/ready/add/done`) + typed Maildir `inbox` + orchestrator delivery + blocker escalation to `fury` |
| `meetings.py` | 2-round chaired meetings (`max_rounds=2`), structured positions, minutes appended to `.hq/meeting.md` |
| `swarm.py` | Parallel Git worktrees, `.swarm-leases.json` (`flock` + atomic replace), stream loop breakers, `safe_git_cmd`, `reap`, `merge_worker` (handles 0-commit `NO_OP` + requires review receipt) |
| `skills_mgr.py` | Startup 1-line index, mid-task BM25/keyword `skill search`, `skill_selections.jsonl` logging, real A/B `skill eval` |
| `mcp_router.py` | MCP inventory (`.mcp.json` + `~/.gemini/antigravity-cli/mcp/`), health check, on-demand schema loading, role filtering, timeout/retry/backoff/fallback |
| `research_crawl.py` | Optional `crawl4ai==0.9.6` plugin (stdlib `urllib` fallback), SSRF guard, disk cache, URL+date citations, `quarantine_untrusted_text()`, Doctor Strange verification |
| `review_gate.py` | Independent fresh-context Hero reviewer (`reviewer != implementer`), runs `cmd_verify` + `cmd_audit` + `de-slop`, issues SHA-bound `APPROVE`/`VETO` receipt |
| `evolve.py` | Post-mission log analysis, 1 bounded proposal + `scan_toxic_skills()`, SHA-256 locked `tuning` -> `held_out` evals, keep or auto-revert |
| `mission.py` | End-to-end 8-step orchestrator (`Intake -> Size -> Kickoff -> Research -> Work/Inbox -> Review -> Debrief/Log -> Report`) |

---

## 2. State Machine & Non-Skippable Stages
- **Tiny tasks** (`tiny`): `INTAKE -> SIZED -> EXECUTING -> REVIEW_GATE -> DEBRIEF -> REPORT -> DONE` (no kickoff meeting; 1 Hero).
- **Medium/Large tasks** (`medium` / `large`): `INTAKE -> SIZED -> KICKOFF_MEETING -> RESEARCH -> EXECUTING -> REVIEW_GATE -> DEBRIEF -> REPORT -> DONE`.
- Every transition is appended to `<state_dir>/missions/<id>/events.jsonl` and `<state_dir>/missions/<id>.json`.
- `merge_worker` and `REPORT` verify exact stage receipts (`STAGE_SKIPPED` if missing).
- `avengers run --resume <id>` replays `events.jsonl` and resumes from the exact incomplete stage/node.

## 3. Assignment Contract & Hero Behavior
`AssignmentContract` requires: `task_id`, `hero` (valid Hero slug), `goal`, `why`, `context`, `owned_files` (non-empty `write_globs`, no `..`), `tools`, `skills`, `limits` (`max_steps`, `timeout_s`), `done_check`, `report_to`.
- Missing fields fail fast with `CONTRACT_VALIDATION_FAILED` before worktree creation.
- **3-Strike Stop Rule:** After 3 failed fixes on the same error/diff, task moves to `dead_letter` and emits a typed `blocker` to `fury`.
- **Honest Output:** Heroes separate `verified_facts` (with `rc=0` proof) from `unknowns` and use `disagree` messages with evidence when specs/assumptions are flawed.

## 4. Typed Maildir Inbox & 2-Round Meetings
- Envelope: `{msg_id, ts, from_hero, to_hero, type: ask|answer|handoff|blocker|disagree|status, task_id, thread_id, reply_to, reply_needed, ttl_s, body}`.
- Between worker turns, `deliver_pending_mail()` routes `new/` → `cur/` and escalates any `blocker` or expired `reply_needed` message to `fury`.
- Meetings (`meetings.py`): Chair (`fury`) opens 1 agenda, runs max 2 rounds (Round 1: positions/risks; Round 2: `concur` or `disagree`), decides, and writes minutes + owners + next actions to `.hq/meeting.md` and `.hq/log.md`.

## 5. Security, Crawl4AI & Eval Integrity
- Web readers get **zero shell** and **zero credentials**; SSRF blocklist rejects RFC1918, loopback, `169.254.169.254`, and `file://`; all crawled text passes through `quarantine_untrusted_text()`.
- `evals/tasks.json` and `scripts/run_eval_suite.py` are SHA-256 locked during `evolve` and verified in GitHub Actions CI against `main`.
