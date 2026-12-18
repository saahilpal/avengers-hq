# Contributing to workrig

1. Describe the user outcome and the smallest safe design.
2. Preserve isolated worktree writes, protected tests, secret stripping, and
   rollback invariants from `AGENTS.md`.
3. Add or update deterministic tests with the change. Do not weaken a test to make
   a run pass.
4. Run `ruff check .` and `python3 -m unittest discover -s tests -v` before opening a
   pull request.
5. Document benchmark impact when changing routing, prompts, context, retries, or
   policy. Mark provider usage as measured only when the provider reports it.

Keep pull requests focused. New skills require a duplicate check, compatible
license, source URL, pinned revision, and security review in
[`SKILLS_REGISTRY.md`](SKILLS_REGISTRY.md).
