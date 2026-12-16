# Skill Proposal: UX Journeys & Interaction State Mapping (`design-ux-journeys`)

## 1. Problem It Solves
Prevents fragmented user flows, missing edge-case states (empty, loading, error, retry, AI uncertainty), and unvalidated assumptions from reaching implementation.

## 2. Intended Users
- Primary: `Kiran` (Design — UX Research, Journeys, Interaction).
- Secondary (with board permission): `Neev` (Product), `Chitra` (Design), `Tejas` (Forge).

## 3. Inputs and Outputs
- **Inputs:** Frozen PRD / user-problem brief from `Neev`, target personas/tasks, and any primary user research or `Satya` evidence.
- **Outputs:** End-to-end user journey map, task flow diagram, and a complete interaction state matrix (happy path, empty, loading/streaming, error/recovery, offline) with explicit `unknown` flags for unvalidated assumptions.

## 4. Dependencies
- None (pure structured workflow and template skill; optional `Shishya` local intern offload for clustering raw interview notes).

## 5. Permissions
- Read access to `.team/board.md` and product PRDs.
- Write access to Design artifacts and `.team/inbox/kiran.md`.

## 6. Risks
- Over-specifying UI visuals before system tokens exist, or treating unverified hypotheses as user facts. Mitigation: separate interaction logic from visual styling (`Chitra`) and require explicit `unknown` tags on untested assumptions.

## 7. How It Will Be Evaluated
- 100% of core user flows specify happy, empty, loading, and error/recovery states.
- Zero dead-end screens or unaddressed PRD acceptance criteria during `Chitra`/`Tejas` handoff review.
