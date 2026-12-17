#!/usr/bin/env bash
set -euo pipefail

TEAM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$HOME/.local/bin"
ln -sf "$TEAM_ROOT/bin/team" "$HOME/.local/bin/team"
echo "Installed: ~/.local/bin/team -> $TEAM_ROOT/bin/team"
echo "Attach to any git repo: cd <repo> && team install && team doctor"
