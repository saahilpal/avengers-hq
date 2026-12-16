#!/usr/bin/env bash
# Marvels HQ — Lightweight Stop Hook
set -euo pipefail

AGENT="${1:-fury}"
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
- [valid_from: $DATE_STR] Repo initialized with Marvels HQ.

## Episodic / Reflexion (Failure Critiques)

## Procedural (Proven Playbooks & Instincts)
EOF
fi

if [ -n "$LESSON" ]; then
  printf -- "- [%s | confidence: %s] %s\n" "$DATE_STR" "$CONFIDENCE" "$LESSON" >> "$MEM_FILE"
fi

echo "[$AGENT] Stop hook complete: memory updated at $MEM_FILE. Agent now off-duty."
