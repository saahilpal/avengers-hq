#!/usr/bin/env bash
# Avengers HQ — Lightweight SessionStart Hook
set -euo pipefail

RAW_AGENT="${1:-fury}"
if [[ ! "$RAW_AGENT" =~ ^[a-z0-9_-]+$ ]]; then
  echo "Error: invalid agent identifier '$RAW_AGENT'." >&2
  exit 1
fi
AGENT="$RAW_AGENT"
REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"

echo "=== Avengers HQ SessionStart ($AGENT) ==="
if [ -f "$REPO_ROOT/.team/board.md" ]; then
  echo "--- Active Board Tasks ---"
  grep -E "^\|.*(in_progress|todo|blocked)" "$REPO_ROOT/.team/board.md" || echo "No active tasks."
else
  echo "No .team/board.md found in $REPO_ROOT."
fi

MEM_FILE="$REPO_ROOT/.agents/memory/${AGENT}.md"
if [ -f "$MEM_FILE" ]; then
  echo "--- Repo Memory ($AGENT) ---"
  head -n 60 "$MEM_FILE"
else
  echo "No repo-scoped memory at $MEM_FILE (will initialize on first write)."
fi
