# Skill Proposal: Product Prioritisation & Roadmap (`product-prioritisation-roadmap`)

## 1. Problem It Solves
Without disciplined prioritisation, backlogs accumulate low-impact requests that burn cloud tokens and engineering cycles. This skill enforces transparent, evidence-backed prioritisation (LNO + Impact/Effort/Risk) and outcome-oriented roadmaps.

## 2. Intended Users
`Neev` (Product — primary), `Vikram` (Leadership), and `Arjun` (Forge — effort/feasibility input).

## 3. Inputs and Outputs
- **Inputs:** Candidate backlog items, strategic goals from `Vikram`, effort/risk estimates from `Arjun`/`Kavach`, and verified market/research signals from `Anvesh`/`Satya`.
- **Outputs:** Ranked Backlog & Roadmap table with: Item, LNO Classification (`Leverage` / `Neutral` / `Overhead`), Impact/Effort/Risk rationale, Dependencies, and explicit `Cut / Deferred` list.

## 4. Dependencies
- `.team/board.md` and `.team/log.md` for decision tracking; optional `Shishya` offload for scoring-table formatting.

## 5. Permissions
- Read/write access to roadmap drafts and `.team/inbox/neev.md`.
- **Forbidden:** Committing external release dates to users or overriding `Vikram` / Assurance release gates.

## 6. Risks
- **False Precision:** Treating guessed impact scores as mathematical truth. Mitigation: pair numeric tiers with explicit assumptions and `unknown` flags.
- **Everything is P0:** Priority inflation. Mitigation: enforce a hard cap on top-priority items and require an explicit `Deferred / Won't Do` section.

## 7. How It Will Be Evaluated
- Every prioritised item includes a clear rationale and an explicit `Deferred / Cut` counterpart.
- Zero unapproved P0 scope creep onto `.team/board.md`.
