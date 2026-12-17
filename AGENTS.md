# workrig (`frank` CLI) — Lean Engineering Harness

1. **Host-first:** Use native subagents, skills, hooks, worktrees, and `bin/frank`.
2. **8-Step Lifecycle:** `Intake` -> `Size` -> `Plan` -> `Research` (if unverified) -> `Build` (isolated worktree) -> `Verify & Review` (fresh non-builder receipt) -> `Report` -> `Learn`.
3. **Neutral Departments:** `lead`, `product`, `research`, `architecture`, `engineering`, `design`, `quality`, `debugging`, `security`, `operations`, `knowledge`.
4. **Skills:** Startup sees only `skills/*/SKILL.md` names + 1-line descriptions; load at most 3 per task (`<=100` lines each).
5. **Hard Gates:** Never claim done without a fresh receipt from final code (`bin/frank verify && bin/frank ratchet && bin/frank audit`). Stop at 3 identical failures. Never force-push, skip hooks, or commit secrets.
