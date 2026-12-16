#!/usr/bin/env bash
# Avengers HQ — Optional Weekly Cron Installer (Sundays 09:00 local time)
set -euo pipefail

HQ_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CRON_LINE="0 9 * * 0 \"$HQ_ROOT/scripts/weekly-refresh.sh\" >> \"$HQ_ROOT/.team/inbox/weekly-refresh.log\" 2>&1"

(crontab -l 2>/dev/null | grep -Fv "$HQ_ROOT/scripts/weekly-refresh.sh" || true; echo "$CRON_LINE") | crontab -
echo "Installed weekly Sunday 09:00 cron job:"
echo "  $CRON_LINE"
