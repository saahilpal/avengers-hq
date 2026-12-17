---
name: typescript-node-craft
description: Write strict TypeScript and Node.js APIs, endpoints, and tests with schema validation and zero `any` leaks.
---

# typescript-node-craft

## When to Use
Building or fixing `.ts`, `.tsx`, `.js`, or Node.js backend code.

## When Not to Use
Python, Go, or Rust codebases.

## Steps
1. **Enable `strict: true` and validate external inputs at boundaries.** *Why:* Catches null/type bugs at compile and runtime.
2. **Return typed errors instead of swallowing rejected promises.** *Why:* Prevents silent 500s.
3. **Run `npm test` and typecheck (`tsc --noEmit`) after final edits.** *Why:* Verifies types and runtime behavior together.

## Common Mistakes
Using `any` to silence compiler errors; ignoring unhandled promise rejections.

## How to Check
`tsc --noEmit` and `npm test` exit `0`.

## Example
Validate request body before handler, then run `npm test`.
