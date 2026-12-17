---
name: tdd-synap-build
description: Build features, helper functions, bugfixes, CLI endpoints, and unit tests in isolated worktrees using red-green TDD and loop breakers.
---

# tdd-synap-build

## When to Use
Implementing any bugfix, CLI command, or multi-file feature.

## When Not to Use
Pure documentation edits or read-only research.

## Steps
1. **Write a failing test first, watch it fail, then write minimal code to pass.** *Why:* Proves the test actually catches the bug.
2. **Work inside an isolated Git worktree with explicit `owned_files`.** *Why:* Prevents parallel workers from overwriting each other.
3. **Stop after 3 failed fixes on the same error and send a `blocker` to Fury.** *Why:* Prevents thrashing and wasted tokens.

## Common Mistakes
Writing implementation before the test; editing files outside `owned_files`.

## How to Check
`avengers verify` exits `0` with real test assertions.

## Example
`avengers spawn --contract contract.json` -> failing test -> fix -> `avengers verify`.
