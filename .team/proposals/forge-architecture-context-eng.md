# Skill Proposal: System Architecture & Context Engineering (`forge-architecture-context-eng`)

## 1. Problem It Solves
Prevents over-engineered systems, unbounded LLM context bloat, missing failure isolation, and unmeasured AI-pipeline assumptions before code is written.

## 2. Intended Users
- Primary: `Arjun` (Forge — System/AI/Context Architecture).
- Secondary (with board permission): `Tejas` (Forge), `Kavach` (Chaos), `Maanak` (Assurance), `Kosha` (Archive).

## 3. Inputs and Outputs
- **Inputs:** Frozen PRD from `Neev`, UX/system constraints from `Design`, threat constraints from `Kavach`, and target repo structure.
- **Outputs:** Concise ADR (reversible vs. irreversible trade-offs), deterministic-first boundary map, context-budget & compaction spec (including CoALA 3-layer memory rules), and failure-mode/timeout design.

## 4. Dependencies
- Optional `synap` CLI for deterministic AST/symbol-graph and blast-radius analysis of existing repos.

## 5. Permissions
- Read access to target repo codebase, `.team/board.md`, and `.agents/memory/`.
- Write access to ADRs/design docs in task scope and `.team/inbox/arjun.md`.

## 6. Risks
- Producing speculative abstractions or unverified latency/token estimates. Mitigation: enforce "simplest architecture that passes acceptance criteria" and mark unmeasured performance claims `unknown`.

## 7. How It Will Be Evaluated
- Every AI feature has an explicit deterministic-first boundary, token/context budget, and failure fallback.
- Zero unreviewed architectural changes before `Tejas` implementation begins.
