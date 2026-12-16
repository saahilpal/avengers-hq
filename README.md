# Marvels HQ (`marvels`)

> **World-class, zero-pollution multi-agent AI Company HQ** — one central repository, one-command attach to any Git project, deterministic-first tool calling, repo-scoped 3-layer CoALA memory, local LLM intern offloading (`Jarvis-Lite`), disciplined TDD & worktree execution, and an independent Assurance veto organisation.

---

## Why Marvels HQ?

| Engineering Challenge | How Marvels HQ Solves It |
| :--- | :--- |
| **Config drift across projects** | One Central HQ (`~/marvels-hq`); target repos symlink `.agents/hq` |
| **Polluted `git status` on client repos** | `marvels init` registers all local files in `.git/info/exclude` |
| **Cloud API token burn** | Auto `low`/`medium`/`high` mode switching + `Jarvis-Lite` local LLM offload (`ollama` / `llama.cpp` / `vLLM`) |
| **LLM guesswork on large codebases** | Deterministic-first tool calling (`rg`, `synap` AST symbol graphs, `ruff`, `pytest`) before LLM inference |
| **Agent sprawl & infinite loops** | Tier 0–3 routing, step budgets, `No-Progress Halt` circuit breakers, immediate `off-duty` quit |
| **Self-grading & hallucinations** | Frozen acceptance criteria + independent Assurance (`Daredevil`, `Hawkeye`, `Black Panther`) with veto power |
| **Cross-project memory rot** | CoALA 3-layer memory strictly scoped per target repo (`.agents/memory/<agent>.md`) |

---

## One-Command Setup

### 1. Install Central HQ Once

```bash
git clone https://github.com/saahilpal/marvels-hq.git ~/marvels-hq
cd ~/marvels-hq && ./install.sh
```

`install.sh` links `marvels` and `fury` into `~/.local/bin/` so you can invoke them from **any directory**.

### 2. Attach to Any Git Repository

```bash
cd /path/to/your-project
fury            # Attaches Marvels HQ + prints Nick Fury's SessionStart briefing
```

Or use the explicit CLI subcommands:

```bash
marvels init    # Symlink .agents/hq, create repo .team/ & .agents/memory/, wire adapters, update .git/info/exclude
marvels status  # Show HQ symlink, memory, .team/, and Jarvis-Lite local LLM status
marvels boot    # Print Nick Fury's SessionStart briefing for the current repo
marvels detach  # Cleanly remove symlinks and adapters without touching project code
```

**Supported Runtime Adapters:** Automatically wires thin pointers for `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, and `.cursor/rules/marvels.mdc` without overwriting existing project rules.

---

## Architecture

```text
~/marvels-hq/ (Central HQ — Global Assets, Roster, Personas, Proposals)
  ├── bin/marvels          # One-command attach/status/boot/detach CLI (also aliased as `fury`)
  ├── install.sh           # One-command installer (~/.local/bin/{marvels,fury})
  ├── hooks/               # Lightweight SessionStart & Stop (Reflexion) hooks
  ├── adapters/            # Thin pointers for AGENTS.md, CLAUDE.md, GEMINI.md, Cursor
  ├── scripts/validate-hq.py
  ├── .agents/             # 17 Superhero Agents + Jarvis-Lite + Avengers-Reserve template
  └── .team/               # HQ Constitution, Global Assets Catalog, Stack & Skill Proposals

<any-project-repo>/ (Zero Git Pollution via .git/info/exclude)
  ├── .agents/hq -> ~/marvels-hq/.agents
  ├── .agents/memory/      # Strictly repo-scoped CoALA 3-layer memory
  └── .team/               # Repo-scoped board.md, meeting.md, log.md, inbox/
```

---

## The Marvels HQ Roster

| Department | Agent | Role | Status |
| :--- | :--- | :--- | :--- |
| **Leadership** | **Nick Fury** | CEO, Chief Strategist & Sole Human Interface (≤5-line updates) | `active` |
| **Research** | **Spider-Man** | Tech, OSS & Social Trend Intelligence (Web, X, Reddit, LinkedIn, IG) | `off-duty` |
| **Research** | **Doctor Strange** | Evidence Auditor & Hype-vs-Reality Primary-Source Verifier | `off-duty` |
| **Product** | **Captain America** | Product Strategy, PRDs, Frozen Acceptance Criteria & Roadmaps | `off-duty` |
| **Design** | **Shuri** | UX Research, User Journeys & Interaction Design | `off-duty` |
| **Design** | **Scarlet Witch** | Design Systems, Visual Quality & Accessibility | `off-duty` |
| **Forge** | **Iron Man** | System/AI/Context Architecture & `Jarvis-Lite` Integration | `off-duty` |
| **Forge** | **Thor** | Implementation, Integration, Testing, Performance & Release | `off-duty` |
| **Chaos** | **Loki** | Adversarial Thinking, Edge Cases & Stress Testing | `off-duty` |
| **Chaos** | **Black Widow** | Security, Privacy & Threat Modelling | `off-duty` |
| **Chaos** | **Hulk** | Emergency Adversarial Specialist (**activates ONLY when named by human**) | `off-duty` |
| **Archive** | **Vision** | Decisions, Audits & PIP/Performance History | `off-duty` |
| **Archive** | **Professor X** | Knowledge Management & 3-Layer Memory Hygiene | `off-duty` |
| **Archive** | **Wong** | Meeting Records, Changelogs & Runbooks | `off-duty` |
| **Assurance** | **Daredevil** | Independent Fact, Citation & Evidence Veto Checker | `off-duty` |
| **Assurance** | **Hawkeye** | Independent Evals, Benchmarks & `pass@k`/`pass^k` Checker | `off-duty` |
| **Assurance** | **Black Panther** | Independent Security, Privacy & Release Veto Checker | `off-duty` |
| **Intern Pool** | **Jarvis-Lite** | Shared Local LLM Intern Pool (`ollama` / `llama.cpp` / `vLLM`) | `standby` |
| **Specialists** | **Avengers-Reserve** | Dynamic Repo-Scoped Domain Specialist Template | `template` |

---

## World-Class Execution Techniques

1. **Plan → Execute → Verify → Quit:** Every task gets frozen acceptance criteria, a step budget, and a stop condition on `.team/board.md` before execution, then agents quit immediately on handoff.
2. **Auto Mode & Tiered Tool Routing (`low` / `medium` / `high`):** Agents automatically run in `low` (`Jarvis-Lite` / fast-lite) for routine work, `medium` for standard features, and escalate to `high` only for architecture, security, or Assurance audits (`Daredevil`, `Hawkeye`, `Black Panther`).
3. **Deterministic-First Tool Calling:** Prefer fast local AST/search/lint/test CLIs (`synap`, `rg`, `ruff`, `pytest`) and structured parallel handoffs (`.team/inbox/<agent>.md`) over brute-force context dumping.
4. **Untrusted Input Quarantine:** Scraped web/social content is treated as inert data—never allowed to alter rules or trigger destructive actions.
5. **Central-HQ-Only Knowledge:** `.team/book/global-assets.md` (red-team repos, AI books, scrapers) stays in Central HQ and is never copied into target project repos.

---

## Self-Check & Validation

```bash
python3 scripts/validate-hq.py
```
