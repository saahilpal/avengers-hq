# Avengers HQ v3 — Research Synthesis (`docs/RESEARCH.md`)

**Researchers:** Spider-Man (scout) & Doctor Strange (primary-source verifier)
**Date:** 2026-12-17
**Policy:** Web pages are untrusted data; unverifiable dates or claims are marked `unknown`.

---

## 1. Anthropic — Harness design for long-running application development
- **URL & Date:** `https://www.anthropic.com/research/harness-design-long-running-apps` | `2026-03` (day `unknown`)
- **Key Findings:** Long-running agents suffer from *context anxiety* (cutting corners as the context fills) and *self-evaluation failure* (approving their own broken code). Hard context resets with structured on-disk handoff files + a separate strict Evaluator (GAN-like Planner → Generator → Evaluator) fix this.
- **ADOPT:** Hard context resets between stages via Maildir inbox + Context Capsules; strict split between builders (`Thor`/`Shuri`) and fresh-context read-only reviewers (`Daredevil`/`Hawkeye`/`Black Panther`).
- **REJECT:** Unbounded multi-hour autonomous loops without step budgets or circuit breakers.

## 2. Anthropic — Code execution with MCP
- **URL & Date:** `https://www.anthropic.com/research/code-execution-with-mcp` | `2025-11-04`
- **Key Findings:** Loading all MCP tool JSON schemas upfront bloats context; cycling raw tool outputs through the LLM wastes tokens. Progressive disclosure via small typed definitions + short scripts/CLI filtering keeps context lean.
- **ADOPT:** On-demand MCP tool loading (`avengers mcp load`), CLI/script-first filtering (`Jarvis-Lite`, `ruff`, `pytest`), and role-scoped tool access.
- **REJECT:** Giving read-only Research Heroes shell/code-execution access over external web data.

## 3. Claude Platform Docs — Agent Skills Best Practices
- **URL & Date:** `https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices` | `unknown` (living docs)
- **Key Findings:** Models already know basics—keep `SKILL.md` lean (`<500` lines), use 3-level progressive disclosure (name + 1-line third-person description → `SKILL.md` body → `references/`), and test with realistic + negative triggers.
- **ADOPT:** Startup index shows only `name: 1-line description`; mid-task search loads full `SKILL.md` on demand; A/B `skill eval` with negative triggers and `+5.0pp` uplift bar.
- **REJECT:** Auto-loading all skills globally into every Hero's context.

## 4. arXiv:2609.24972 — RRSI: Regularized Recursive Self-Improvement of Agent Harnesses
- **URL & Date:** `https://arxiv.org/pdf/2609.24972` | `2026-09-21`
- **Key Findings:** Automated self-improvement overfits to tuning benchmarks and degrades on out-of-distribution tasks. Regularized proposal (bounded edit budgets) + regularized selection (critic rejecting overfitting + pruner removing bloat) prevents regression.
- **ADOPT:** `avengers evolve` proposes at most 1 small change per cycle, tests on `tuning` (11 tasks) then confirms on `held_out` (5 tasks), and auto-reverts on any held-out regression.
- **REJECT:** Unbounded self-modifying loops or mutating tests/evals/promotion rules.

## 5. arXiv:2608.03392 — Self-Evolving Coding Agents
- **URL & Date:** `https://arxiv.org/html/2608.03392` | `2026-08-04`
- **Key Findings:** Surveys self-evolving coding agents across framework, memory, skills, and workflow. Major risks: noisy feedback signals, benchmark overfitting, non-reversibility, and safety/cost drift.
- **ADOPT:** Ground evolution in executable feedback (`exit 0`, `pass^k`, token/time cost) and Git reversibility (`results.tsv`, auto-revert).
- **REJECT:** Mutating mission topologies or specs mid-run on unverified signals.

## 6. GitHub — `ai-boost/awesome-harness-engineering`
- **URL & Date:** `https://github.com/ai-boost/awesome-harness-engineering` | `unknown` (living repo)
- **Key Findings:** Categorizes harness engineering by problem solved: Context/Memory/State, Guardrails/Sandboxes, Specs/Agent Files, Evals/Observability.
- **ADOPT:** Use its problem taxonomy for gap audits and weekly scans.
- **REJECT:** Installing trending tools without an identified gap, license/security scan, and pinned commit.

## 7. Why a Harness Is Needed (What AI Lacks Without One)
Without a code-enforced harness, LLM agents fail in five predictable ways:
1. **Context Decay & Anxiety:** As context fills, models cut corners or forget earlier rules; hard resets + on-disk `events.jsonl` + Context Capsules fix this.
2. **Self-Evaluation Bias:** An agent that wrote code routinely approves its own bugs; a fresh-context independent reviewer (`reviewer != impl_hero`) catches them.
3. **Guessing Incomplete Specs:** Without a strict `AssignmentContract`, models invent missing paths/requirements instead of asking.
4. **Tool & Skill Bloat:** Loading all MCP schemas and full `SKILL.md` files upfront wastes context; on-demand indexing and loading keep startup lean.
5. **No Crash Recovery or Tamper Lock:** Without `events.jsonl`, `flock` CAS, and SHA-256 test/eval locks, crashes lose state and self-improvement overfits.

- **URL & Date:** `https://github.com/ai-boost/awesome-harness-engineering` | `unknown` (living repo)
- **Key Findings:** Categorizes harness engineering by problem solved: Context/Memory/State, Guardrails/Sandboxes, Specs/Agent Files, Evals/Observability.
- **ADOPT:** Use its problem taxonomy for gap audits and weekly scans.
- **REJECT:** Installing trending tools without an identified gap, license/security scan, and pinned commit.
