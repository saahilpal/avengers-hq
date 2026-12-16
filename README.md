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
avengers status     # Check HQ link, repo memory, and Jarvis-Lite local LLM status
avengers boot       # Print Nick Fury's SessionStart briefing
avengers detach     # Remove symlinks and adapters without touching your code
```

---

## Meet the Avengers

Every member has a clear job, a 5-person researched operating persona, and strict rules—no overlapping work, no silent guessing, and no wasted tokens.

### Leadership
- **Nick Fury** (`fury.md`) — *Director & CEO.* Runs strategy, assigns tasks, enforces budgets, spawns specialists, and is the only agent who talks directly to you (5-line max updates).

### Research
- **Spider-Man** (`spiderman.md`) — *Tech & Trend Scout.* Tracks open-source releases, agent workflows, and builder signals across the web, X, Reddit, LinkedIn, and Instagram.
- **Doctor Strange** (`strange.md`) — *Evidence Auditor.* Cuts through social hype—traces every claim back to primary docs, source code, and real benchmarks.

### Product & Design
- **Captain America** (`cap.md`) — *Product Lead.* Frames user problems, writes crisp specs, and locks acceptance criteria before anyone writes code.
- **Shuri** (`shuri.md`) — *UX Architect.* Maps user journeys, interaction flows, and usability edge cases.
- **Scarlet Witch** (`wanda.md`) — *Design Systems & Accessibility.* Ensures visual consistency, clean UI polish, and accessible interfaces.

### Forge (Engineering)
- **Iron Man** (`stark.md`) — *Chief Systems & AI Architect.* Designs system architecture, context pipelines, AST repo mapping (`synap`), and `Jarvis-Lite` local-LLM routing.
- **Thor** (`thor.md`) — *Lead Builder & Release Engineer.* Writes production code, tests, performance tuning, and handles release prep.

### Chaos (Red Team & Resilience)
- **Loki** (`loki.md`) — *Adversarial Breaker.* Hunts edge cases, race conditions, and hidden assumptions before users hit them.
- **Black Widow** (`widow.md`) — *Security & Threat Modeller.* Protects auth boundaries, secrets, privacy, and untrusted-input quarantine.
- **Punisher** (`punisher.md`) — *Authorized Red-Team & Gap Hunter.* Built on the `SnailSploit/Claude-Red` taxonomy to audit scripts, CI/CD, APIs, and workflows for real gaps.
- **Hulk** (`hulk.md`) — *Emergency Heavy Hitter.* Stays asleep until **you** explicitly call `Hulk` by name for an all-out emergency audit.

### Archive (Memory & Records)
- **Vision** (`vision.md`) — *Audit & Performance Keeper.* Maintains decision logs, scorecards, and PIP records.
- **Professor X** (`xavier.md`) — *Memory & Knowledge Curator.* Keeps repo-scoped 3-layer CoALA memory sharp and prunes outdated facts.
- **Wong** (`wong.md`) — *Librarian & Runbook Keeper.* Organizes meeting notes, changelogs, and operational runbooks.

### Independent Assurance (Release Veto)
Checkers never share the builder's loop and can block any release until fixed or explicitly approved by you:
- **Daredevil** (`daredevil.md`) — *Truth & Citation Checker.* Verifies facts, file paths, and primary sources.
- **Hawkeye** (`hawkeye.md`) — *Evals & Precision Checker.* Enforces test coverage and `pass@k` / `pass^k` reliability bars.
- **Black Panther** (`panther.md`) — *Security & Release Gatekeeper.* Audits permissions, untrusted-input safety, and release risk.

### Local Interns & Dynamic Specialists
- **Jarvis-Lite** (`interns/`) — *Local LLM Intern Pool.* Offloads log filtering, summaries, and boilerplate to local models (`ollama`, `llama.cpp`, `vLLM`) to cut cloud API costs.
- **Avengers-Reserve** (`specialists/`) — *On-Demand Domain Experts.* Spawned per project by Nick Fury (doctor for healthcare, quant for finance, counsel for legal) and retired when done.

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
3. **Zero Git Pollution:** `avengers assemble` symlinks `.agents/hq`, creates repo-scoped `.team/` and `.agents/memory/`, wires `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, and `.cursor/rules/avengers.mdc`, and hides them locally in `.git/info/exclude`.
4. **Simple Human English:** Every agent talks in plain, short English—no jargon, no filler, and `unknown` whenever something cannot be verified.
5. **Weekly Self-Improvement:** Run `./scripts/weekly-refresh.sh` (or `./scripts/install-weekly-cron.sh` for Sunday 9am runs) to scan new tools, clean memory, and stage proposals for your approval.

---

## Validation

```bash
python3 scripts/validate-hq.py
```
