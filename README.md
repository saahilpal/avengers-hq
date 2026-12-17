![Avengers HQ](assets/avengers-hq-banner.jpg)

# Avengers HQ (`avengers`)

> **One Python stdlib engineering harness. One command to attach to any Git repo. Zero `git status` clutter.**

Avengers HQ turns AI coding assistants (Claude Code, Gemini CLI, Codex, Cursor, OpenCode, Aider) into a coordinated team driven by **code, not markdown wishes**. Every stage, assignment contract, Maildir message, 2-round meeting, independent review, and eval lock is enforced in Python 3 stdlib (`scripts/avengers_core/`), with `crawl4ai==0.9.6` as an optional isolated research plugin.

---

## Why a Harness Is Needed (What AI Lacks Without One)

1. **Context Decay & Anxiety:** Long sessions fill context and cause models to cut corners. Avengers HQ writes state to `events.jsonl` on disk and compiles isolated Context Capsules per Hero.
2. **Self-Evaluation Bias:** An AI that writes code often approves its own bugs. Avengers HQ blocks every merge unless a fresh-context Hero (`reviewer != impl_hero`) runs `verify`, `audit`, and `de-slop` and signs a SHA-matched receipt.
3. **Guessing Incomplete Specs:** Without a contract, models guess missing paths and checks. `spawn_worker` rejects any assignment missing `goal`, `owned_files`, `tools`, `skills`, `limits`, `done_check`, or `report_to`.
4. **Tool & Skill Bloat:** Loading every MCP schema and `SKILL.md` upfront floods context. Startup exposes only names and 1-line descriptions; full schemas and skills load on demand.
5. **Overfitting Self-Improvement:** `avengers evolve` locks `evals/tasks.json` with SHA-256, tests on `tuning`, confirms on `held_out`, and reverts on any regression.

---

## Quickstart

```bash
# 1. Install CLI (~/.local/bin/avengers and ~/.local/bin/fury)
git clone https://github.com/saahilpal/avengers-hq.git ~/avengers-hq
cd ~/avengers-hq && ./install.sh

# 2. Attach ONCE to any Git repo (auto-wires LLM + cap takeover; hidden via .git/info/exclude)
cd /path/to/your-project
avengers assemble

# Every future session boots Captain America (cap) automatically via SessionStart.

# 3. Run an autonomous mission
avengers run "Add multiply helper and unit test"

# 4. Detach cleanly anytime (preserves .hq/ logs & memory)
avengers detach
```

---

## Real Example Run

```text
$ avengers run "Add multiply helper"
{
  "ok": true,
  "data": {
    "mission_id": "m-fc05941e",
    "size": "tiny",
    "jarvis_calls": 1,
    "total_nodes": 1,
    "selected_skills": ["tdd-synap-build", "python-craft"],
    "verdict": "APPROVE",
    "report": "Mission m-fc05941e (tiny): PASS.\nProof: avengers verify rc=0, avengers audit rc=0, avengers de-slop rc=0.\nSkills: tdd-synap-build, python-craft.\nUncertain: none. Decision needed: none."
  }
}
```

---

## Architecture

```mermaid
flowchart TD
  Boss["Human Boss"] --> Intake["1. Intake & Sizing (Captain America / cap)"]
  Intake -->|"tiny"| Work["4. Worktrees & Typed Maildir Inbox"]
  Intake -->|"medium / large"| Kickoff["2. Kickoff Meeting (<=2 rounds, Wong scribes)"]
  Kickoff --> Research["3. Research (Crawl4AI + Doctor Strange)"]
  Research --> Work
  Work -->|"blocker / expired ask"| Intake
  Work --> Review["5. Fresh-Context Review Gate (Daredevil)"]
  Review -->|"VETO"| Work
  Review -->|"APPROVE (HEAD SHA)"| Debrief["6. Debrief, Log (Vision) & Memory (Xavier)"]
  Debrief --> Report["7. Short Cap Report (<=5 lines)"]
```

---

## Commands

| Command | Purpose |
| :--- | :--- |
| `avengers assemble` / `detach` | Attach HQ (`.hq/`, `.agents/skills/`, adapters, hooks) or detach cleanly |
| `avengers run "<mission>" [--resume <id>]` | Run 8-step mission state machine (`events.jsonl` crash-resumable) |
| `avengers spawn --contract <json>` | Spawn isolated Git worktree worker after strict contract validation |
| `avengers gate <id> <impl> [checker]` | Run Tier 3 worker -> fresh-context independent review -> merge |
| `avengers meeting <id> <kind> <agenda> [heroes]` | Run <=2-round chaired meeting and write minutes + owners |
| `avengers board {list\|hash\|ready\|add\|done}` | DAG board with `flock` + SHA-256 CAS |
| `avengers inbox {send\|list\|ack\|deliver} <hero>` | Typed Maildir inbox (`ask/answer/handoff/blocker/disagree/status`) + Fury escalation |
| `avengers skill {index\|search\|list\|enable\|disable\|audit\|eval}` | 1-line startup index, mid-task search, frontmatter lint, A/B eval |
| `avengers mcp {list\|health\|load}` | Inventory connected MCP servers, health-check, on-demand role-filtered load |
| `avengers crawl <url> [hero]` | Optional `crawl4ai==0.9.6` plugin with SSRF block, cache, and quarantine |
| `avengers memory {add\|correct\|prune\|list} <hero>` | CoALA SQLite 3-layer memory with score decay & AST staleness pruning |
| `avengers intern "<prompt>"` | Offload bounded `low`-tier tasks to local `Jarvis-Lite` (Ollama) |
| `avengers cost` / `reserve <domain>` | Inspect local token/USD savings or spawn an on-demand senior specialist |
| `avengers wire <provider\|auto>` | Configure local/cloud LLM backend (`ollama`, `openai`, `anthropic`, `gemini`) |
| `avengers audit` / `verify` / `de-slop` / `evolve` | MCP03/secret audit, test ratchet, anti-slop scan, locked self-improvement |
| `avengers doctor` / `status` / `boot` / `map` | Health checks, runtime status, `SessionStart`, Python AST repo map |

### Slash Commands & 37 Senior Skills
`avengers assemble` exports `.claude/commands/` (`/intake`, `/plan`, `/review`, `/qa`, `/ship`, `/cost`) and links **37** single-standard `SKILL.md` skills covering leadership/management (first-principles thinking, creative brainstorming, decision tradeoffs, conflict triage, stakeholder discovery, risk prioritization), harness/context engineering (parallel swarm, context capsules, token optimization), engineering crafts (TDD, debugging, refactoring, DB migrations, API contracts, observability, profiling, browser QA, code review, release discipline), and security/assurance (prompt-injection defense, postmortems, verification gates, CoALA memory). See [docs/IMPORTED_SKILLS.md](docs/IMPORTED_SKILLS.md) for pinned external provenance.

---

## Harness Limits & Security Notes

- **Parallelism & Loops:** Worktrees cap `timeout_s` (`1..600s`), kill hung process groups (`killpg`), and trip circuit breakers after 4 identical tool calls or 3 identical errors/fixes.
- **Web & Untrusted Data:** `avengers crawl` blocks private/loopback/link-local IPs (`SSRF_BLOCKED`), strips bidi/zero-width Unicode, redacts secrets, flags prompt injections, and runs with zero shell or credential access.
- **Hooks (`hooks/avengers-hook.py`):** Fail-closed on malformed JSON (exit 2); blocks `--no-verify`, `git push --force`, destructive `rm`, unverified package installs, and edits to `.git/hooks/`, `.mcp.json`, or `.frozen-tests.json`.
- **Eval Integrity:** `evals/tasks.json`, `scripts/run_eval_suite.py`, and `security_verify.py` are SHA-256 locked during `evolve` and verified in GitHub Actions CI (`.github/workflows/ci.yml`).
