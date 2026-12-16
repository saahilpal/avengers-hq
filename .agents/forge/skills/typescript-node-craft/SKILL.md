---
name: typescript-node-craft
description: Iron Man & Thor's TypeScript/Node.js weapon—use for TS/JS backends, CLIs, and packages; enforces strict types, zero `any` escape hatches, biome/eslint, and vitest/jest/npm test proof.
---

# TypeScript & Node Craft (Forge Tech Weapon)

**Iron Man** locks strict contracts; **Thor** verifies builds and tests.

## Rules
1. **Strict Types:** Never paper over type errors with `any` or `@ts-ignore`. Parse untrusted JSON/API inputs with schema validation (or explicit type guards) at boundaries.
2. **Async & Resource Safety:** Always handle rejected promises, close streams/timers, and pass `AbortSignal` / timeouts on network calls.
3. **Verify:** Run `tsc --noEmit`, linter (`biome` / `eslint`), and `npm test` (or `avengers verify`) after your final edit.
