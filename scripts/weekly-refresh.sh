#!/usr/bin/env bash
# Avengers HQ — Weekly Self-Improvement Trigger
# Validates HQ integrity and stages a weekly refresh brief in .team/inbox/.
# Never installs packages/skills or pushes to main automatically (human approval required).
set -euo pipefail

HQ_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WEEK_ID="$(date +%Y-W%V)"
DATE_STR="$(date +%Y-%m-%d)"
INBOX_FILE="$HQ_ROOT/.team/inbox/weekly-refresh-${WEEK_ID}.md"

python3 "$HQ_ROOT/scripts/validate-hq.py"

if [ -f "$INBOX_FILE" ] && grep -q "^Status: pending_review" "$INBOX_FILE"; then
  echo "Weekly brief $INBOX_FILE already pending review; skipping overwrite."
  exit 0
fi

cat > "$INBOX_FILE" <<EOF
# Weekly Self-Improvement Trigger ($WEEK_ID — $DATE_STR)

Status: pending_review
Owner: Nick Fury -> Spider-Man + Doctor Strange + Professor X -> Assurance

## Weekly Checklist
1. **Spider-Man (Research, low/medium):** Scan latest AI harnesses, agent scrapers, red-team repos, and workflows (Web, X, Reddit, LinkedIn, Instagram).
2. **Doctor Strange (Research, high):** Verify all candidates against primary repos, release notes, and benchmarks (mark unverifiable claims \`unknown\`).
3. **Professor X (Archive, low):** Update \`.team/book/global-assets.md\` & \`.team/book/harness-synthesis.md\` (Central HQ only) and prune stale CoALA memory.
4. **Assurance (Daredevil, Hawkeye, Black Panther — high):** Audit citations, evals, and Untrusted Input Quarantine.
5. **Nick Fury (CEO):** Stage any new install/skill proposals in \`.team/proposals/\` and present a <=5-line weekly digest to the human owner.
EOF

echo "Weekly self-improvement brief staged at $INBOX_FILE ($WEEK_ID)."
