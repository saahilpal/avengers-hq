#!/usr/bin/env bash
# Marvels HQ — Easy One-Command Installer
set -euo pipefail

HQ_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"

mkdir -p "$BIN_DIR"
chmod +x "$HQ_ROOT/bin/marvels" "$HQ_ROOT/hooks/session-start.sh" "$HQ_ROOT/hooks/stop.sh"

ln -sfn "$HQ_ROOT/bin/marvels" "$BIN_DIR/marvels"
ln -sfn "$HQ_ROOT/bin/marvels" "$BIN_DIR/fury"

echo "Marvels HQ installed to $BIN_DIR/{marvels,fury}"
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) echo "Add to your shell profile: export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
esac
echo "Quick Start: cd <any-git-repo> && fury   # (or: marvels init)"
