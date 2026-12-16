---
name: coala-memory-ops
description: Vision, Professor X & Wong's Archive weapon—maintain 3-layer CoALA memory (<200 lines) in `.hq/memory/`, decision logs in `.hq/log.md`, and meeting notes in `.hq/meeting.md`.
---

# CoALA Memory & Archive Ops (Archive Armory)

**Vision** tracks decisions and scorecards, **Professor X** curates `.hq/memory/<hero>.md`, and **Wong** keeps `.hq/meeting.md` and runbooks crisp.

## Protocol
1. **3-Layer Memory (Professor X):** Keep `.hq/memory/<hero>.md` under 200 lines across `Semantic` (facts with `valid_from`), `Episodic` (`What failed -> Root cause -> Rule`), and `Procedural` (proven playbooks). Prune stale lines before appending.
2. **Decision & PIP Audit (Vision):** Record architecture/scope decisions in `.hq/log.md` and any PIPs (7 required fields) in `.hq/performance.md`.
3. **Meeting Serialization (Wong):** Keep `.hq/meeting.md` strictly `[HH:MM] Hero (Dept): short message`.
