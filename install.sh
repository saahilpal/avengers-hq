#!/usr/bin/env bash
# Avengers HQ — One-Command Installer (works both locally and via curl | bash)
set -euo pipefail

REPO_URL="https://github.com/saahilpal/avengers-hq.git"
DEFAULT_HQ="$HOME/avengers-hq"
BIN_DIR="$HOME/.local/bin"

SCRIPT_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/bin/avengers" ]; then
  HQ_ROOT="$SCRIPT_DIR"
else
  HQ_ROOT="$DEFAULT_HQ"
  if [ -d "$HQ_ROOT/.git" ]; then
    echo "Updating existing Avengers HQ at $HQ_ROOT..."
    if ! git -C "$HQ_ROOT" pull --ff-only; then
      echo "Warning: git pull --ff-only failed (local changes in $HQ_ROOT); keeping local copy." >&2
    fi
  else
    echo "Cloning Avengers HQ into $HQ_ROOT..."
    git clone "$REPO_URL" "$HQ_ROOT"
  fi
fi

mkdir -p "$BIN_DIR"
chmod +x "$HQ_ROOT/bin/avengers" "$HQ_ROOT/hooks/session-start.sh" "$HQ_ROOT/hooks/stop.sh" "$HQ_ROOT/scripts/weekly-refresh.sh" "$HQ_ROOT/scripts/install-weekly-cron.sh"

ln -sfn "$HQ_ROOT/bin/avengers" "$BIN_DIR/avengers"
ln -sfn "$HQ_ROOT/bin/avengers" "$BIN_DIR/cap"
ln -sfn "$HQ_ROOT/bin/avengers" "$BIN_DIR/fury"

echo "Avengers HQ installed to $BIN_DIR/{avengers,cap,fury} (HQ: $HQ_ROOT)"
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) echo "Add to your shell profile: export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
esac
echo "Next: cd <any-git-repo> && avengers assemble"
