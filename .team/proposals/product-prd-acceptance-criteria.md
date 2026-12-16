# Skill Proposal: Product PRD & Frozen Acceptance Criteria (`product-prd-acceptance-criteria`)

## 1. Problem It Solves
Vague specs ("make it intuitive and fast") cause rework, scope creep, and subjective QA arguments between Product, Forge, and Assurance. This skill produces lean PRDs with binary, testable, frozen Acceptance Criteria ready for `.team/board.md`.

## 2. Intended Users
`Neev` (Product — primary), `Arjun` & `Tejas` (Forge), `Kiran` (Design), and `Maanak` & `Tarka` (Assurance).

## 3. Inputs and Outputs
- **Inputs:** Approved Problem Framing Brief, technical constraints from `Arjun`, UX constraints from `Kiran`, and security/edge-case notes from `Kavach`/`Rudra`.
- **Outputs:** Concise 1-page PRD with: Scope, Explicit Non-Goals, User Flows/Edge Cases, Frozen Acceptance Criteria (binary pass/fail), and Rollback/Verification hooks.

## 4. Dependencies
- `.team/board.md` task template; optional `Shishya` offload for boilerplate section scaffolding.

## 5. Permissions
- Read/write access to product spec files and `.team/inbox/neev.md`.
- **Forbidden:** Altering frozen Acceptance Criteria after Forge execution begins without explicit `Vikram` / human sign-off.

## 6. Risks
- **Spec Bloat:** Multi-page documents that obscure core requirements. Mitigation: enforce concise, checklist-driven formatting.
- **Untestable Criteria:** Subjective adjectives slipping into Acceptance Criteria. Mitigation: require observable input/output or command-verified assertions.

## 7. How It Will Be Evaluated
- 100% of Acceptance Criteria are binary/testable without subjective interpretation.
- ≥90% first-pass clarity score from Forge (`Arjun`/`Tejas`) and Assurance (`Maanak`).
