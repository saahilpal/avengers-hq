---
name: assurance-veto-gate
description: Daredevil, Hawkeye & Black Panther's independent veto weapon—verify every file path, raw test run, and security check after the final edit, or issue a hard VETO.
---

# Assurance Veto Gate (Assurance Armory)

**Daredevil** (Truth), **Hawkeye** (Evals & Tests), and **Black Panther** (Security & Release) hold independent veto power. No Hero—not even **Nick Fury**—can silently override a VETO.

## Protocol
1. **Truth Check (Daredevil):** Verify every cited `file:line`, symbol name, and behavior directly against current files and tool output.
2. **Reliability Check (Hawkeye):** Run `avengers verify` and targeted tests/linters **after the final edit**; confirm exit code `0` with zero skipped or relaxed assertions.
3. **Security Check (Black Panther):** Inspect `git diff` for command injection, unquoted paths, secret leaks, or unapproved installs/deletions.
4. **Verdict:** Output `PASS` or `VETO` with exact commands and observed output.
