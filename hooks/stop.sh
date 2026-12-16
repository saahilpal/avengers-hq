#!/usr/bin/env bash
# Avengers HQ — Stop Hook (supports .hq/ in attached repos and .team/ in Central HQ)
set -euo pipefail

STDIN_DATA=""
if [ ! -t 0 ]; then
  STDIN_DATA="$(cat || true)"
fi

RAW_HERO="${1:-}"
LESSON="${2:-}"
CONFIDENCE="${3:-0.7}"
SECTION="${4:-Procedural}"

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
  MEM_DIR="$REPO_ROOT/.hq/memory"
else
  MEM_DIR="$REPO_ROOT/.agents/memory"
fi
MEM_FILE="$MEM_DIR/${HERO}.md"
DATE_STR="$(date +%Y-%m-%d)"

mkdir -p "$MEM_DIR"
if [ ! -f "$MEM_FILE" ]; then
  cat > "$MEM_FILE" <<EOF
# $HERO — Repo-Scoped 3-Layer Memory (Max 200 Lines)

## Semantic (Distilled Facts)
- [valid_from: $DATE_STR] Repo initialized with Avengers HQ.

## Episodic / Reflexion (Failure Critiques)

## Procedural (Proven Playbooks & Instincts)
EOF
fi

if [ -n "$LESSON" ]; then
  LINE_COUNT="$(wc -l < "$MEM_FILE" | tr -d ' ')"
  if [ "$LINE_COUNT" -ge 200 ]; then
    echo "[$HERO] Memory cap reached (200 lines); prune before appending." >&2
  elif command -v python3 >/dev/null 2>&1; then
    python3 - "$MEM_FILE" "$DATE_STR" "$CONFIDENCE" "$SECTION" "$LESSON" <<'PY'
import sys
mem_file, date_str, conf, section, lesson = sys.argv[1:6]
clean = " ".join(lesson.splitlines()).strip()[:240]
entry = f"- [{date_str} | confidence: {conf}] {clean}\n"
with open(mem_file, encoding="utf-8") as f:
    lines = f.readlines()

headers = {
    "semantic": "## Semantic",
    "episodic": "## Episodic",
    "procedural": "## Procedural",
}
target = headers.get(section.lower(), "## Procedural")
idx = next((i for i, l in enumerate(lines) if l.startswith(target)), None)
if idx is None:
    lines.append("\n" + entry)
else:
    insert_at = idx + 1
    while insert_at < len(lines) and not lines[insert_at].startswith("## "):
        insert_at += 1
    lines.insert(insert_at, entry)

with open(mem_file, "w", encoding="utf-8") as f:
    f.writelines(lines)
PY
  else
    SAFE_LESSON="$(printf '%s' "$LESSON" | tr '\n' ' ' | cut -c1-240)"
    printf -- "- [%s | confidence: %s] %s\n" "$DATE_STR" "$CONFIDENCE" "$SAFE_LESSON" >> "$MEM_FILE"
  fi
fi

echo "[$HERO] Stop hook complete: memory updated at $MEM_FILE. Now off-duty."
