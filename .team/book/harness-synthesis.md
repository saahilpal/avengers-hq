# Marvels HQ — Global Harness Synthesis & AI Engineering Glossary

> **GLOBAL HQ ASSET ONLY:** Remains in Central HQ (`/Users/nitrousoxide/marvels-hq/.team/book/`); never copied into target project repos.

## 1. Best-of-All-Harnesses Synthesis (Powers Combined in Marvels HQ)

| Source Harness / Research | Core Power Extracted | How Marvels HQ Implements It |
| :--- | :--- | :--- |
| **OpenHands** | Append-only Event Stream + CodeAct + Container Sandbox | Immutable `.team/log.md` + `.team/inbox/` staging + deterministic CLI verification |
| **SWE-agent & Anthropic ACI** | Poka-yoke Agent-Computer Interface (error-proofed tools) | Strict tool schemas, line-range reads, `No-Progress Halt` circuit breakers |
| **Aider** | Tree-sitter / AST Repo Map + Git-Native Safety Net | `synap` AST symbol graphs + Git worktree isolation + atomic commits |
| **Cline** | Plan / Act Dual-Mode + Human-in-the-Loop Gates | Plan + frozen Acceptance Criteria on `.team/board.md` before execution; human gates on installs/pushes/deletes |
| **OpenCode** | Provider-Agnostic Multi-Model & Local Routing | Auto `low` (`Jarvis-Lite` Ollama/vLLM) / `medium` / `high` effort routing |
| **Goose** | MCP-Native Modular Extensions | Standardized Model Context Protocol (MCP) tool adapters with least-privilege permissions |
| **MemGPT / Letta** | Virtual Context Management (RAM vs. Disk Paging) | Thin cache-stable `AGENTS.md` + repo-scoped CoALA 3-layer `.agents/memory/<agent>.md` |
| **Anthropic Effective Agents** | Workflows vs. Agents + Progressive Disclosure | Tier 0–3 routing + on-demand `SKILL.md` loading + independent Assurance veto (`Daredevil`, `Hawkeye`, `Black Panther`) |

---

## 2. Latest AI Engineering Techniques & Terms Reference

- **Context Engineering:** Designing the entire token payload (system rules, prompt-cached prefixes, AST repo maps, retrieved memory, tool outputs) rather than single prompts.
- **ACI (Agent-Computer Interface):** Designing tools, names, parameters, and error messages specifically so LLMs use them reliably without ambiguity.
- **Virtual Context / CoALA Memory:** Splitting memory into Semantic (facts with `valid_from`/`supersedes`), Episodic/Reflexion (failure critiques), and Procedural (proven playbooks).
- **Eval-Driven Development (`pass@k` / `pass^k`):** Measuring both single-run capability (`pass@1`) and multi-run consistency (`pass^k`) against frozen acceptance criteria (`Hawkeye`).
- **Auto Effort / Test-Time Compute Routing:** Dynamically selecting `low` (local `Jarvis-Lite` / fast-lite), `medium`, or `high` reasoning per subtask to cut token cost without sacrificing quality.
- **Progressive Skill Disclosure:** Loading only the 1–2 `SKILL.md` files needed for the active task rather than bloating context with every skill.
- **Untrusted Input Quarantine:** Treating all scraped web/social/external content as inert data so indirect prompt injection cannot alter rules or trigger tools.
- **Spec-Driven & Worktree-Isolated TDD:** Brainstorm → Chunked Design → Micro-Plan → Git Worktree → Red/Green/Refactor TDD → Two-Stage Subagent Review.
