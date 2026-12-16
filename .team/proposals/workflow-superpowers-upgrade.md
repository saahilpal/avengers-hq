# Sutra AI — Workflow Upgrade Proposal (`obra/superpowers` Integration)

**Authors:** `Anvesh` (Research), `Satya` (Evidence Audit), `Arjun` (Forge Architecture)  
**Retrieval Date:** `2026-12-16`  
**Status:** `Proposed — Pending Human Approval`  
**Reference:** `https://github.com/obra/superpowers` (verified via `search_web` on `2026-12-16`; exact stars/commit date: `unknown`)

---

## 1. Why Adopt `obra/superpowers` Mechanics?

AI coding agents routinely fail by rushing straight into multi-file edits without clarifying intent, isolating workspaces, writing tests first, or keeping context clean. `obra/superpowers` solves this with a composable pipeline of hard-gated engineering skills:

> **Brainstorm / Q&A → Chunked Design → Micro-Task Plan → Git Worktree Isolation → Red/Green/Refactor TDD → Subagent-Driven Two-Stage Review**

Sutra AI already enforces `.team/board.md` locks, Tier 0–3 cost routing, `Shishya` local-LLM offload, and independent `Assurance` vetoes. Integrating `superpowers` mechanics upgrades **how** Sutra AI executes engineering work without adding bloated frameworks.

---

## 2. The 6-Stage `superpowers` Pipeline Mapped to Sutra AI

| Stage | `obra/superpowers` Mechanic | Sutra AI Mapping & Owners | Hard Gate / Invariant |
| :--- | :--- | :--- | :--- |
| **1. Brainstorm / Q&A** | Socratic clarification before any code is written (`brainstorming`) | `Neev` (Product) + `Kiran` (Design) + `Arjun` (Forge); surfaced through `Vikram` to human | **Hard-Gate:** Zero code edits until intent, edge cases, and assumptions are clarified and approved. |
| **2. Chunked Design** | Small, digestible spec/design chunks approved incrementally | `.team/board.md` **Frozen Acceptance Criteria** + concise design doc | Reject monolithic specs; freeze scope and acceptance criteria before planning tasks. |
| **3. Micro-Task Plan** | Bite-sized tasks (2–5 min steps) with exact file paths & checks (`writing-plans`) | `.team/board.md` task row + step budget + stop condition | Every task has explicit target files, verification command, and stop condition. |
| **4. Git Worktree Isolation** | Isolated branch/workspace + clean baseline test run (`using-git-worktrees`) | `Tejas` (Forge) creates `git worktree` per feature/fix | Main working tree stays untouched; baseline tests MUST pass before task 1 starts. |
| **5. Red/Green/Refactor TDD** | Write failing test first (Red) → minimal pass (Green) → clean up (Refactor) (`test-driven-development`) | `Tejas` (Forge) + `Rudra` (Chaos edge cases) | **Strict Rule:** Code written before a failing test is deleted and rewritten test-first. |
| **6. Subagent-Driven Two-Stage Review** | Fresh isolated subagent per task (`subagent-driven-development`) + dual review gate | Parent orchestrator (`Arjun`/`Vikram`) dispatches fresh subagent with minimal context packet; **Stage 1:** Spec Compliance (`Neev`/`Tarka`); **Stage 2:** Code Quality & Security (`Assurance`: `Maanak`/`Rakshak`) | Subagents never inherit bloated chat history; both review stages must pass before advancing or merging. |

---

## 3. Integration with Sutra AI Tier 0–3 Routing

To prevent process overhead on trivial work while enforcing full rigor on high-risk builds, `superpowers` gates scale strictly by **Tier**:

| Sutra Tier | Scope & Budget | `superpowers` Pipeline Profile |
| :--- | :--- | :--- |
| **Tier 0 (Intern Offload)** | Routine extraction, formatting, boilerplate, log filtering (`Shishya`) | **Bypass pipeline.** Supervisor sends bounded prompt + schema to `Shishya`, verifies output, and commits. |
| **Tier 1 (Simple / Lookup / Small Fix)** | 1 agent, ≤8 tool calls, no subagents | **Lightweight:** Confirm assumption → Red/Green test (if code) → Verify exit code → Quit. No worktree or brainstorm ceremony. |
| **Tier 2 (Feature / Analysis / Comparison)** | 2–3 agents, non-overlapping scopes, ≤15 tool calls each | **Standard:** Brief Q&A + Frozen Acceptance Criteria → Micro-Task Plan → `git worktree` (if multi-file code) → Red/Green/Refactor TDD → Single-pass peer/Assurance check. |
| **Tier 3 (Architecture / Major Build / Release)** | Multi-department + mandatory independent `Assurance` veto | **Full 6-Stage `superpowers`:** Mandatory Brainstorm/Q&A → Chunked Design → Micro-Task Plan → `git worktree` + clean baseline → Strict Red/Green/Refactor TDD → Fresh Subagent per task + **Two-Stage Review** (Spec Compliance + Assurance Quality/Security Gate). |

---

## 4. `Shishya` Local-LLM Offload Inside the Pipeline

`Shishya` (`ollama`, `llama.cpp`, `vLLM`, `LM Studio`) acts as a **Tier 0 assistant** inside the `superpowers` lifecycle without ever holding merge or decision authority:

1. **Brainstorm & Planning Support:** Summarize long repo files or `synap` context packs into concise bullet briefs for `Neev`/`Arjun` (never makes product decisions).
2. **TDD Scaffolding:** Generate repetitive test-fixture boilerplate or parameterized input tables for `Tejas` to review and turn into real Red tests.
3. **Subagent Context Packing:** Pre-filter verbose test logs or diff hunks before passing them to Stage 1 / Stage 2 reviewers—keeping cloud frontier context windows in the 40–60% smart zone.
4. **Fallback Invariant:** If the local runner (`ollama`) is unreachable, log `local_llm: unavailable` and route cleanly to cloud Tier 1 without stalling the pipeline.
5. **Mandatory Verification:** Supervisors (`Tejas`, `Arjun`, `Satya`) verify 100% of `Shishya` outputs before any file is written or committed.

---

## 5. Circuit Breakers, Memory Hygiene & Rollout

- **No-Progress Halt:** If a subagent repeats an identical tool call twice, oscillates on a failing Red/Green test, or hits its step budget, it halts immediately, logs the blocker in `.team/inbox/<agent>.md`, and escalates to `Vikram`.
- **CoALA Memory Update:** Upon worktree merge/completion, `Kosha`/`Tejas` record `What failed → Root cause → Rule for next time` in `.agents/memory/<agent>.md` (≤200 lines) and release the `.team/board.md` lock.
- **No Unapproved Installs:** Sutra AI adopts `obra/superpowers` *mechanics* natively via `.team/` protocols and existing local skills—no external plugin installation is executed without explicit human approval.

### Proposed Next Steps (Pending Human Approval)
1. Ratify the Tier-scaled `superpowers` matrix above into `.team/board.md` operating templates.
2. Pilot the full 6-stage pipeline on the next Tier 3 feature build using `git worktree` + `Tejas` TDD + `Assurance` two-stage review.
