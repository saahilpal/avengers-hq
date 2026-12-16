# Skill Proposal: Decision & Audit Trails (`archive-decision-audit-trails`)

## 1. Problem It Solves
Critical architectural decisions, scope changes, Assurance vetoes, and performance/PIP actions get lost in transient chat or overwritten logs, causing repeated mistakes and weak accountability.

## 2. Intended Users
- Primary: `Lekha` (Archive).
- Secondary (with `.team/board.md` permission): `Vikram` (Leadership), `Arjun` (Forge), `Tarka` (Assurance).

## 3. Inputs and Outputs
- **Inputs:** Decision context, alternatives considered, `.team/board.md` task records, Assurance reviews, or `Vikram` PIP/review directives.
- **Outputs:** Append-only ADR entries in `.team/log.md` (with `supersedes` links) and 7-field PIP/performance records in `.team/performance.md`.

## 4. Dependencies
- None (structured markdown templates + optional `Shishya` local intern for log normalization).

## 5. Permissions
- Read access to `.team/` and repo diffs; append/supersede write access to `.team/log.md` and `.team/performance.md` (never silent deletion of history).

## 6. Risks
- Bureaucratic overhead slowing down small Tier 1 changes. Mitigation: apply full ADRs only to Tier 2/3 architectural, policy, or irreversible decisions.

## 7. How It Will Be Evaluated
- 100% of Tier 2/3 decisions logged with context/alternatives/reversibility, 100% of PIPs containing all 7 constitutional fields, and zero unlogged historical edits.
