![Avengers HQ](assets/avengers-hq-banner.jpg)

# Avengers HQ (`avengers`)

> **One central AI engineering HQ. One command to assemble in any Git repo. Zero `git status` clutter.**

Avengers HQ turns any coding assistant (Claude Code, Gemini CLI, Codex, Cursor) into a coordinated, high-discipline engineering team. Keep all agent definitions, research, and security playbooks in one central repo (`~/avengers-hq`), attach them to any project with `avengers assemble`, and keep every target repository 100% clean using `.git/info/exclude`.

---

## One-Command Setup

### 1. Give this one command to your AI agent

Paste this into Claude Code, Gemini CLI, Codex, or Cursor:

```text
Clone https://github.com/saahilpal/avengers-hq.git to ~/avengers-hq, run ./install.sh, and then run `avengers assemble` inside my current repo.
```

### 2. Or run one command in your terminal

**Shell one-liner (no Node required):**
```bash
curl -fsSL https://raw.githubusercontent.com/saahilpal/avengers-hq/main/install.sh | bash
```

**Or install as an npm CLI package:**
```bash
npm install -g github:saahilpal/avengers-hq
```

### 3. Assemble in any Git project

```bash
cd /path/to/your-project
avengers assemble
```

Other commands:
```bash
avengers run "<mission>"   # Run 9-stage Superpowers mission (--resume <id>)
avengers wire <provider>   # Wire Ollama, LM Studio, vLLM, OpenAI, Anthropic, Gemini
avengers doctor | status   # Check capabilities, hooks, skills, and Jarvis-Lite
avengers board | inbox     # DAG CAS board + Maildir inbox
avengers memory | skill    # CoALA SQLite memory + .hq/skills.toml manager
avengers spawn | gate | merge | reap  # Worktree swarm + Assurance gate
avengers de-slop | evolve | audit | verify  # Anti-slop, safe evolution, MCP03/ratchet checks
avengers intern "<prompt>" # Offload low-tier task to local Jarvis-Lite (Ollama)
avengers map | boot | detach  # synap AST map, SessionStart, or clean detach
```

---

## Meet the Avengers

![Avengers HQ Units](assets/avengers-team-poster.jpg)

Every member has one clear job, a 5-person researched playbook, and zero overlap.

| Unit | Avenger | Role | How They Work |
| :--- | :--- | :--- | :--- |
| **Leadership** | **Nick Fury** | CEO & Director | Takes your short goal, hunts edge cases first, sets the plan and budget, and is the only one who talks to you (5 lines max). |
| **Research** | **Spider-Man** | Tech & Trend Scout | Scans GitHub, web docs, X, Reddit, LinkedIn, and Instagram for useful tools and new patterns. |
| **Research** | **Doctor Strange** | Fact-Checker | Rejects hype—verifies every claim against primary docs, source code, and real benchmarks, or marks it `unknown`. |
| **Product** | **Captain America** | Product Lead | Turns your idea into a clear spec and locks acceptance criteria on `.team/board.md` before coding starts. |
| **Design** | **Shuri** | UX Architect | Maps user flows, interaction states, and edge cases so nothing feels clunky. |
| **Design** | **Scarlet Witch** | Design & A11y | Keeps spacing, typography, visual consistency, and accessibility sharp. |
| **Forge** | **Iron Man** | Chief Architect | Designs simple systems, context pipelines, AST repo maps (`synap`), and `Jarvis-Lite` local LLM routing. |
| **Forge** | **Thor** | Lead Builder | Ships clean code, writes tests first, tunes performance, and prepares releases. |
| **Chaos** | **Loki** | Edge-Case Breaker | Tries to break assumptions, find race conditions, and trigger weird failure modes before users do. |
| **Chaos** | **Black Widow** | Security & Privacy | Guards auth boundaries, secrets, permissions, and untrusted-input quarantine. |
| **Chaos** | **Punisher** | Red-Team Gap Hunter | Uses the `Claude-Red` taxonomy to audit scripts, CI/CD, APIs, and workflows for real holes. |
| **Chaos** | **Hulk** | Emergency Specialist | Stays off-duty until **you** call `Hulk` by name for an all-out emergency teardown. |
| **Archive** | **Vision** | Audit & Scorecards | Logs key decisions, tracks team scorecards, and records PIPs in `.team/performance.md`. |
| **Archive** | **Professor X** | Memory Curator | Keeps repo-scoped 3-layer memory (`.agents/memory/`) clean and retires stale facts. |
| **Archive** | **Wong** | Runbook Keeper | Organizes `.team/meeting.md`, changelogs, and operational runbooks. |
| **Assurance** | **Daredevil** | Truth Veto | Checks every fact, file path, and citation against raw files—blocks unverified claims. |
| **Assurance** | **Hawkeye** | Eval & Test Veto | Checks test coverage and `pass@k` / `pass^k` reliability—blocks flaky work. |
| **Assurance** | **Black Panther** | Security & Release Veto | Checks permissions, untrusted-input safety, and release risk—blocks unsafe ships. |
| **Intern Pool** | **Jarvis-Lite** | Local LLM Interns | Runs routine summaries, log filtering, and boilerplate on local models (`ollama`/`vLLM`) to save cloud tokens. |
| **Specialists** | **Avengers-Reserve** | On-Demand Experts | Spawned per project by Nick Fury (doctor, quant, lawyer, etc.) and retired when the project ends. |

### How a Mission Runs (In Action)

1. **You drop a short message:** *"Add Stripe billing."*
2. **Nick Fury + Loki + Captain America** map out the edge cases (webhooks, retries, idempotency, refunds) and lock the acceptance bar on `.team/board.md`.
3. **Jarvis-Lite** (`low` mode) handles boilerplate and doc summaries locally; **Iron Man + Thor** (`medium`/`high`) design and build the code with tests.
4. **Black Widow + Punisher** probe for security and webhook/auth gaps.
5. **Daredevil, Hawkeye, and Black Panther** verify raw test output and code independently—if anything fails, the release is blocked until fixed.
6. **Nick Fury** gives you a 3–5 line summary and everyone goes `off-duty`.

---

## How the Team Works Together

```mermaid
flowchart LR
  Boss["You (Boss)"] --> Fury["Nick Fury (CEO)"]
  Fury -->|"Plan + Frozen Criteria"| Build["Forge / Product / Design / Research"]
  Fury -->|"Tier 0 Offload"| Jarvis["Jarvis-Lite (Local LLM)"]
  Build --> Chaos["Chaos (Loki, Widow, Punisher)"]
  Chaos --> Assurance["Assurance Veto (Daredevil, Hawkeye, Panther)"]
  Assurance -->|"PASS"| Ship["Ready for Your Approval"]
```

1. **Plan → Do → Check → Quit:** Every task gets a plan, step budget, and frozen acceptance criteria on `.team/board.md`. When done, the agent writes its handoff to `.team/inbox/` and goes `off-duty`.
2. **Auto Mode Switching (`low` / `medium` / `high`):** Agents automatically run in `low` (`Jarvis-Lite` or fast models) for routine tasks, `medium` for features, and `high` only for architecture, security, and Assurance checks.
3. **Zero Git Pollution:** `avengers assemble` creates `.hq/` (`heroes/`, `board.md`, `meeting.md`, `log.md`, `memory/`, `inbox/`), links all 15 department `SKILL.md` weapons into `.agents/skills/`, exports all 18 named Heroes to `.claude/agents/`, wires `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/avengers.mdc`, `opencode.json`, `.aider.conf.yml`, plus Claude/Gemini hooks, and hides them locally via `.git/info/exclude`.
4. **Simple Human English:** Every Hero talks in plain, short English—no jargon, no filler, and `unknown` whenever something cannot be verified.
5. **Safe Self-Improvement:** Run `avengers evolve` (or `./scripts/weekly-refresh.sh`) to scan trending repos, run ToxicSkills quarantine + SHA-256 `pass^3` locks, and stage proposals for your approval.

---

## Validation

```bash
avengers doctor && avengers audit && avengers verify
python3 scripts/test-hq-v2.py && python3 scripts/validate-hq.py
```
