---
name: python-backend
description: Write clean Python 3.11+ stdlib code with explicit errors and ruff compliance.
---

# python-backend

## When to Use
Editing or adding .py modules.

## When Not to Use
Frontend-only CSS/TSX changes.

## Steps
1. Read target state/files before acting.
2. Run: `ruff check . && python3 -B -m py_compile *.py`
3. Verify output before reporting.

## Typical AI Mistakes
- Using except: pass, broad Exception, or mutable defaults.

## Check
ruff check . and unittest pass.
