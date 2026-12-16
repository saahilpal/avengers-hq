---
name: python-craft
description: Iron Man & Thor's Python weapon—use when writing or debugging Python code; enforces stdlib-first design, type hints, ruff linting, pytest TDD, and zero silent except blocks.
---

# Python Craft (Forge Tech Weapon)

**Iron Man** designs clean modules; **Thor** ships typed, tested Python.

## Rules
1. **Stdlib & Existing Helpers First:** Prefer `pathlib`, `json`, `urllib`, `subprocess`, `dataclasses`, and existing repo utilities before adding packages (ask the boss before installing new deps).
2. **Fail Loudly:** Never use bare `except:` or silent `except Exception: pass`. Validate inputs at boundaries and raise clear errors.
3. **Type Hints & Small Functions:** Type public function signatures (`def f(x: str) -> int:`) and keep functions focused with early returns.
4. **Verify:** Run `ruff check .` and `pytest` (or `avengers verify`) after your final edit.
