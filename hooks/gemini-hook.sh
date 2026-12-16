#!/usr/bin/env bash
# Avengers HQ — Gemini CLI Hook Wrapper (strict JSON stdout, logs on stderr)
set -euo pipefail

HQ_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EVENT="${1:-SessionStart}"
STDIN_DATA=""
if [ ! -t 0 ]; then
  STDIN_DATA="$(cat || true)"
fi

case "$EVENT" in
  SessionStart)
    CTX="$(printf '%s' "$STDIN_DATA" | "$HQ_ROOT/hooks/session-start.sh" fury 2>&1 || true)"
    if command -v python3 >/dev/null 2>&1; then
      python3 -c 'import json, sys; print(json.dumps({"hookSpecificOutput": {"additionalContext": sys.argv[1]}}))' "$CTX"
    else
      echo "{}"
    fi
    ;;
  BeforeTool)
    if printf '%s' "$STDIN_DATA" | "$HQ_ROOT/hooks/pre-tool-use.sh"; then
      echo "{}"
    else
      exit $?
    fi
    ;;
  SessionEnd)
    printf '%s' "$STDIN_DATA" | "$HQ_ROOT/hooks/stop.sh" fury >&2 || true
    echo "{}"
    ;;
  *)
    echo "{}"
    ;;
esac
