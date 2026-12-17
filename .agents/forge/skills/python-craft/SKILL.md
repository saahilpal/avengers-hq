---
name: python-craft
description: Write clean, stdlib-first Python helpers, functions, bugfixes, sqlite/db code, and unit test suites (unittest/pytest) with ruff and zero silent excepts.
---

# python-craft

## When to Use
Writing or debugging Python modules, helpers (`paginate`, `slugify`, `multiply`), CLI tools, or `db.py`.

## When Not to Use
Non-Python files or frontend CSS/React work.

## Steps
1. **Use Python stdlib (`pathlib`, `json`, `sqlite3`, `subprocess`, `urllib`) before adding deps.** *Why:* Zero-dependency code installs fast and breaks less.
2. **Never swallow errors with bare `except:` or `except Exception: pass`.** *Why:* Silent failures hide real bugs.
3. **Write `unittest` or `pytest` tests with real assertions and run `ruff check .`.** *Why:* Proves behavior without test theater.

## Common Mistakes
Adding external packages without asking; leaving `TODO` or `NotImplementedError` stubs.

## How to Check
`ruff check .` and `python3 -m unittest` (or `pytest`) exit `0`.

## Example
Add `slugify(text)` in `text_utils.py`, test edge cases in `test_text.py`, run `ruff check .`.
