# Skill Proposal: Product Discovery Framing (`product-discovery-framing`)

## 1. Problem It Solves
Teams frequently jump straight to building AI features ("solution-first") before validating whether a real user/domain problem exists, who the user is, or what measurable outcome defines success. This skill enforces structured problem framing before any PRD or code is written.

## 2. Intended Users
`Neev` (Product — primary), `Kiran` (Design), `Vikram` (Leadership), and `Vishesh` (Specialists).

## 3. Inputs and Outputs
- **Inputs:** Strategic goal or feature request, verified research from `Anvesh`/`Satya`, and user/domain context.
- **Outputs:** Concise Problem Framing Brief containing: Target User/Persona, Core Problem Statement, Evidence/Assumptions (`verified` vs. `unknown`), Desired Outcome Metrics, Non-Goals, and Key Risks (Value, Usability, Feasibility, Viability).

## 4. Dependencies
- `.team/board.md` context and verified Research inputs (`Anvesh`/`Satya`); optional `Shishya` offload for formatting interview/competitor tables.

## 5. Permissions
- Read/write access to product briefs and `.team/inbox/neev.md`.
- **Forbidden:** Modifying frozen `.team/board.md` acceptance criteria mid-sprint without `Vikram` / human approval, or fabricating user quotes/metrics.

## 6. Risks
- **Analysis Paralysis:** Over-researching simple Tier 1 tasks. Mitigation: scale framing depth to Tier 1/2/3 complexity.
- **Unverified Assumptions:** Treating guesses as user facts. Mitigation: explicitly tag unvalidated assumptions as `unknown` and route to `Satya`/`Kiran`.

## 7. How It Will Be Evaluated
- 100% of Tier 2/3 initiatives have a written Problem Statement, Non-Goals, and measurable outcome before PRD drafting.
- Reduction in mid-build scope pivots caused by unclear user problems.
