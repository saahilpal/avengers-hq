#!/usr/bin/env bash
# Avengers HQ — PreToolUse Safety Gate (Black Widow & Black Panther)
# Deterministic hook: exits 2 (stderr) to block destructive/bypass commands; exits 0 otherwise.
set -euo pipefail

STDIN_DATA=""
if [ ! -t 0 ]; then
  STDIN_DATA="$(cat || true)"
fi

[ -n "$STDIN_DATA" ] || exit 0
command -v python3 >/dev/null 2>&1 || exit 0

printf '%s' "$STDIN_DATA" | python3 -c '
import json, re, sys
try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(0)

ti = data.get("tool_input") or {}
cmd = ti.get("command", "") if isinstance(ti, dict) else ""
if not isinstance(cmd, str) or not cmd:
    sys.exit(0)

BLOCK_PATTERNS = [
    (r"--no-verify\b", "git --no-verify bypasses verification gates"),
    (r"\bgit\s+push\s+.*(?:--force|-f)\b", "force-push requires explicit human approval"),
    (r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?\s+(?:/|~|\$HOME)(?:\s|$)", "destructive root/home rm blocked"),
]

for pat, reason in BLOCK_PATTERNS:
    if re.search(pat, cmd):
        print(f"Blocked by Avengers HQ (Black Widow & Black Panther): {reason}.", file=sys.stderr)
        sys.exit(2)
'
