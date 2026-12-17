#!/usr/bin/env bash
set -euo pipefail

TEAM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$HOME/.local/bin"
ln -sf "$TEAM_ROOT/bin/workrig" "$HOME/.local/bin/workrig"
echo "Installed: ~/.local/bin/workrig -> $TEAM_ROOT/bin/workrig"
echo "Run anywhere in a git repo: workrig run \"<goal>\" | workrig status"
