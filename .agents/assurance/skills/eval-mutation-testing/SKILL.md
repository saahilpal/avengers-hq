---
name: eval-mutation-testing
description: Inject canary bugs (logic flips, slop, stripped assertions) to prove test suites and review gates actually catch regressions. Do NOT skip on assurance gates.
---

# eval-mutation-testing

## When to Use
Validating test suite strength, assurance review gates, or CI quality checks.

## When Not to Use
Running routine inner-loop edits where standard `avengers verify` suffices.

## Steps
1. Define deterministic canary mutants: logic flip (`==` -> `!=`), silent fallback (`except: pass`), and test theater (`assert True`).
2. Run each mutant through `avengers verify`, `avengers de-slop`, and `run_independent_review` in a temp repo.
3. Require **0% mutant survival** (every mutant must fail with the expected error code).
4. Fix any blind spot in tests or AST ratchets before releasing.

## Common Mistakes
- Measuring only line coverage (why: 100% coverage with weak assertions still lets bugs ship).

## How to Check
Run `run_eval_suite.py` canary mutation checks and verify 0% survival rate.

## Example
Injecting `except Exception: pass` triggers `SLOP_DETECTED`; stripping `assertEqual` triggers `TEST_THEATER_DETECTED`.
