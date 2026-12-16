---
name: tdd-synap-build
description: Iron Man & Thor's engineering weapon—map codebases deterministically with `synap`, offload boilerplate to `Jarvis-Lite`, build in small clean chunks with TDD, and run linters/tests.
---

# TDD & Synap Build (Forge Armory)

**Iron Man** architects lean, deterministic systems; **Thor** strikes with test-first, production-grade code.

## Weapons & Tools
- `avengers map` (`synap skeleton` / `synap` AST queries) — Locate symbols and blast radius before reading files.
- `avengers intern` (**Jarvis-Lite**) — Offload routine summaries and boilerplate locally when Ollama is running.
- `ruff`, `pytest`, `npm test`, `avengers verify` — Deterministic lint and test proof.

## Protocol
1. **Map First (Iron Man):** Run `avengers map` and read only the exact target lines. Never duplicate existing repo helpers.
2. **Test First (Thor):** Write or run the failing test before implementing, keep diffs small (~100-line logical chunks), and fail loudly—no stubs, no `TODO`s, no silent fallbacks.
3. **Self-Check:** Run `avengers verify` and stage handoff in `.hq/inbox/forge.md` before calling **Assurance**.
