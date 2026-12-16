# Skill Proposal: CoALA 3-Layer Memory Hygiene (`archive-memory-hygiene`)

## 1. Problem It Solves
Agent memory files grow unboundedly, accumulate stale or contradicted facts, duplicate playbooks, and suffer context rot—degrading agent accuracy and wasting tokens.

## 2. Intended Users
- Primary: `Kosha` (Archive).
- Secondary (with `.team/board.md` permission): All agents maintaining `.agents/memory/<agent>.md`, `Arjun` (Forge).

## 3. Inputs and Outputs
- **Inputs:** Target repo `.agents/memory/<agent>.md` files, `.team/book/INDEX.md`, and recent Reflexion/handoff entries.
- **Outputs:** Compacted, 3-layer compliant memory files (≤200 lines each, Semantic with `valid_from`/`supersedes`, Episodic/Reflexion, Procedural) and updated `.team/book/INDEX.md`.

## 4. Dependencies
- Deterministic line-count/link-check scripts (`wc -l`, `rg`) and optional `Shishya` local intern for duplicate detection and compaction drafts.

## 5. Permissions
- Read/write access to `.agents/memory/*.md` and `.team/book/INDEX.md`; read access to `.team/inbox/*.md` and `.team/log.md`.

## 6. Risks
- Accidentally pruning active Reflexion rules or promoting unverified external data into Semantic memory. Mitigation: require `supersedes` tags rather than silent deletion and verify primary provenance.

## 7. How It Will Be Evaluated
- 100% of memory files ≤200 lines, zero broken index links, zero secrets/PII in memory, and measurable reduction in repeated-mistake incidents.
