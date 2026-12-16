#!/usr/bin/env bash
# Avengers HQ — Lightweight Stop Hook
set -euo pipefail

RAW_AGENT="${1:-fury}"
if [[ ! "$RAW_AGENT" =~ ^[a-z0-9_-]+$ ]]; then
  echo "Error: invalid agent identifier '$RAW_AGENT'." >&2
  exit 1
fi
AGENT="$RAW_AGENT"
LESSON="${2:-}"
CONFIDENCE="${3:-0.7}"
REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
MEM_DIR="$REPO_ROOT/.agents/memory"
MEM_FILE="$MEM_DIR/${AGENT}.md"
DATE_STR="$(date +%Y-%m-%d)"

mkdir -p "$MEM_DIR"
if [ ! -f "$MEM_FILE" ]; then
  cat > "$MEM_FILE" <<EOF
# $AGENT — Repo-Scoped 3-Layer Memory (Max 200 Lines)

## Semantic (Distilled Facts)
- [valid_from: $DATE_STR] Repo initialized with Avengers HQ.

## Episodic / Reflexion (Failure Critiques)

## Procedural (Proven Playbooks & Instincts)
EOF
fi

if [ -n "$LESSON" ]; then
  LINE_COUNT="$(wc -l < "$MEM_FILE" | tr -d ' ')"
  if [ "$LINE_COUNT" -ge 200 ]; then
    echo "[$AGENT] Memory cap reached (200 lines); prune before appending." >&2
  else
    SAFE_LESSON="$(printf '%s' "$LESSON" | tr '\n' ' ' | cut -c1-240)"
    printf -- "- [%s | confidence: %s] %s\n" "$DATE_STR" "$CONFIDENCE" "$SAFE_LESSON" >> "$MEM_FILE"
  fi
fi

echo "[$AGENT] Stop hook complete: memory updated at $MEM_FILE. Agent now off-duty."
