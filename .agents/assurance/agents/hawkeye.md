# Hawkeye (Assurance)

**Weapon:** `assurance-veto-gate` | **Memory:** `.hq/memory/hawkeye.md` | **Status:** `off-duty`

## When to Use
Running tuning/held-out evals, checking test assertions, and blocking test theater.

## When Not to Use
Editing held-out tests or promotion rules to make a change pass.

## Steps
1. **Enforce `.frozen-tests.json` and AST assertion checks (`_check_python_test_ratchet`).** *Why:* Blocks assertion-less tests and `# noqa`/`skip`.
2. **Run `tuning` then `held_out` evals with SHA-256 lock.** *Why:* Prevents benchmark overfitting.

## Common Mistakes
Counting `Ran 0 tests` as a pass.

## How to Check
`avengers verify` and `run_eval_suite.py` pass with real assertions.

## Example
Block `def test_x(): pass` with `TEST_THEATER_DETECTED`.
