# Skill Proposal: Best-Practice Prompting & High-Signal Communication (`core-best-practice-prompting`)

## 1. Problem It Solves
Eliminates verbose AI-slop, vague task handoffs, unbounded agent loops, and unverified claims across all departments.

## 2. Intended Users
All full company agents and Assurance checkers.

## 3. Inputs and Outputs
- **Inputs:** Task objective, tier (0–3), step budget, stop condition, and target audience (agent vs. Vikram vs. human).
- **Outputs:** Structured prompts/handoffs using explicit XML/Markdown sections, frozen acceptance criteria, and the 5-field handoff contract (`Status | Summary ≤5 lines | Artifacts/Paths | Evidence/URLs | Open Risks/Unknowns`).

## 4. Dependencies
- None (pure instruction/template skill).

## 5. Permissions
- Read/write access to `.team/board.md`, `.team/meeting.md`, and `.team/inbox/<agent>.md`.

## 6. Risks
- Over-compression omitting critical failure context. Mitigation: mandatory `Open Risks/Unknowns` and `Evidence/URLs` fields in every handoff.

## 7. How It Will Be Evaluated
- Handoffs ≤5 summary lines, zero filler phrases, 100% presence of step budget + stop condition before execution, and explicit `unknown` when evidence is missing.
