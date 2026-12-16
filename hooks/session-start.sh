#!/usr/bin/env bash
# Avengers HQ — SessionStart Hook (supports .hq/ in attached repos and .team/ in Central HQ)
set -euo pipefail

STDIN_DATA=""
if [ ! -t 0 ]; then
  STDIN_DATA="$(cat || true)"
fi

RAW_HERO="${1:-}"
if [ -z "$RAW_HERO" ] && [ -n "$STDIN_DATA" ] && command -v python3 >/dev/null 2>&1; then
  RAW_HERO="$(printf '%s' "$STDIN_DATA" | python3 -c 'import json,sys
try:
 d=json.load(sys.stdin)
 print(d.get("hero", d.get("agent", "fury")))
except Exception:
 print("fury")' 2>/dev/null || echo "fury")"
fi
RAW_HERO="${RAW_HERO:-fury}"

if [[ ! "$RAW_HERO" =~ ^[a-z0-9_-]+$ ]]; then
  echo "Error: invalid hero identifier '$RAW_HERO'." >&2
  exit 1
fi
HERO="$RAW_HERO"
REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"

if [ -d "$REPO_ROOT/.hq" ]; then
  STATE_DIR="$REPO_ROOT/.hq"
  MEM_FILE="$REPO_ROOT/.hq/memory/${HERO}.md"
else
  STATE_DIR="$REPO_ROOT/.team"
  MEM_FILE="$REPO_ROOT/.agents/memory/${HERO}.md"
fi

echo "=== Avengers HQ SessionStart ($HERO) ==="
if [ -f "$STATE_DIR/board.md" ]; then
  echo "--- Active Missions ($STATE_DIR/board.md) ---"
  grep -E "^\|.*(in_progress|todo|blocked)" "$STATE_DIR/board.md" || echo "No active missions."
else
  echo "No board.md found in $STATE_DIR."
fi

if [ -d "$STATE_DIR/inbox" ]; then
  INBOX_FILES="$(find "$STATE_DIR/inbox" -maxdepth 1 -type f -name '*.md' ! -name '.gitkeep' 2>/dev/null | sort || true)"
  if [ -n "$INBOX_FILES" ]; then
    echo "--- Pending Inbox Handoffs ---"
    printf '%s\n' "$INBOX_FILES" | sed "s|$REPO_ROOT/||"
  fi
fi

if command -v ollama >/dev/null 2>&1; then
  echo "--- Jarvis-Lite: available ($(command -v ollama)) ---"
else
  echo "--- Jarvis-Lite: unavailable (cloud fallback) ---"
fi

if [ -f "$MEM_FILE" ]; then
  echo "--- Repo Memory ($HERO) ---"
  head -n 60 "$MEM_FILE"
else
  echo "No repo-scoped memory at $MEM_FILE (will initialize on first Stop)."
fi

echo "--- Nick Fury Command Gate ---"
echo "1. Edge-case hunt (Loki, Black Widow, Captain America) -> 2. Lock board.md -> 3. Dispatch Heroes in parallel -> 4. Assurance veto (Daredevil, Hawkeye, Black Panther) -> 5. Update board/meeting/memory."
