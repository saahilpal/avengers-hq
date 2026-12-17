#!/usr/bin/env bash
set -euo pipefail

TEAM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$HOME/.local/bin"
ln -sf "$TEAM_ROOT/bin/frank" "$HOME/.local/bin/frank"
echo "Installed: ~/.local/bin/frank -> $TEAM_ROOT/bin/frank"
echo "Attach to any git repo: cd <repo> && frank install && frank doctor"
