# Skill Proposal: Runbooks, Changelogs & Meeting Serialization (`archive-runbooks-docs`)

## 1. Problem It Solves
Parallel subagent handoffs sit unserialized in `.team/inbox/`, while release changelogs and operational runbooks drift out of sync with actual CLI/code behaviour.

## 2. Intended Users
- Primary: `Lipi` (Archive).
- Secondary (with `.team/board.md` permission): `Vikram` (Leadership), `Tejas` (Forge), `Tarka` (Assurance).

## 3. Inputs and Outputs
- **Inputs:** `.team/inbox/<agent>.md` handoffs, `.team/board.md`, git commit/release diffs, and verified CLI/test outputs.
- **Outputs:** Serialized `.team/meeting.md` & `.team/board.md` updates, Diátaxis-structured `docs/runbooks/*.md` (with preconditions, exact commands, rollback, and verification), and release `CHANGELOG.md` entries.

## 4. Dependencies
- Deterministic git/CLI tools (`git log`, `rg`) and optional `Shishya` local intern for commit-to-changelog drafting.

## 5. Permissions
- Read access to repo code/git history and `.team/inbox/*.md`; write access to `.team/meeting.md`, `.team/board.md`, `CHANGELOG.md`, and `docs/runbooks/*.md`.

## 6. Risks
- Documenting untested commands or stale flags. Mitigation: require fresh verification output (or explicit `unknown`) for every runbook command before sign-off.

## 7. How It Will Be Evaluated
- 100% of serialized handoffs preserve all 5 required fields, 100% of runbooks include rollback + verification steps, and zero doc-code drift in Assurance checks.
