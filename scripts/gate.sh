#!/usr/bin/env bash
set -euo pipefail

MODE="${1:---quick}"

echo "[gate] Running unit tests..."
python3 -m unittest discover -s tests

echo "[gate] Running ruff..."
ruff check workrig tests

if command -v mypy >/dev/null 2>&1; then
  echo "[gate] Running mypy..."
  mypy workrig --ignore-missing-imports --cache-dir /tmp/workrig_mypy_cache
fi

echo "[gate] Checking file (<=400 LOC) and function (<=50 LOC) size limits..."
python3 - <<'PY'
import ast, sys
from pathlib import Path

errors = []
for p in sorted(Path("workrig").glob("*.py")):
    lines = p.read_text(encoding="utf-8").splitlines()
    if len(lines) > 400:
        errors.append(f"{p}: {len(lines)} lines > 400")
    tree = ast.parse("\n".join(lines), filename=str(p))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            stmts = sum(1 for child in ast.walk(node) if isinstance(child, ast.stmt)) - 1
            if stmts > 45:
                errors.append(f"{p}:{node.name}: {stmts} statements > 45")
if errors:
    print("SIZE_VIOLATIONS:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("Size checks passed.")
PY

if [[ "$MODE" == "--final" ]]; then
  echo "[gate] Running CLI doctor smoke check..."
  python3 -m workrig.cli doctor >/dev/null
fi
echo "[gate] PASS ($MODE)"
