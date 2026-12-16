# Punisher — Gap & Security Audit (Marvels HQ)

- **Status:** `completed` (staged for `Nick Fury` & `Black Panther` review; no code modified)
- **Summary:**
  Audited 11 core Marvels HQ scripts, hooks, validators, and governance docs. Found 3 P0 issues (unsanitized `AGENT` path traversal in `hooks/session-start.sh` & `hooks/stop.sh`, writable Central HQ symlink `.agents/hq` in `bin/marvels`, and unquoted cron path + silent brief overwrite in `scripts/install-weekly-cron.sh` & `scripts/weekly-refresh.sh`), 4 P1 bugs/gaps (`vikram` legacy alias + incomplete `.git/info/exclude` cleanup in `bin/marvels`, missing `+x` in `install.sh` for `scripts/`, shallow checks in `scripts/validate-hq.py`, and loose `board.md` grep + missing smoke tests), plus 3 P2 workflow/hygiene gaps.
- **Artifacts/Paths:**
  - `/Users/nitrousoxide/marvels-hq/.team/inbox/punisher.md`
  - `/Users/nitrousoxide/marvels-hq/.team/proposals/chaos-punisher-redteam-ops.md`
- **Evidence/URLs:**
  - Observed directly in `bin/marvels`, `install.sh`, `hooks/session-start.sh`, `hooks/stop.sh`, `scripts/validate-hq.py`, `scripts/weekly-refresh.sh`, `scripts/install-weekly-cron.sh`, `package.json`, `AGENTS.md`, `.team/constitution.md`, `.team/board.md`, `.team/book/global-assets.md`, `.team/proposals/chaos-security-threat-modelling.md`.
- **Open Risks/Unknowns:**
  - Runtime behavior of `npm` tarball packaging (`package.json`) and cron execution on macOS TCC/Full Disk Access were not executed (`unknown` in this static audit).

---

## Ranked Findings (P0 / P1 / P2)

### P0 — Critical Security & Data Integrity Risks

1. **Path Traversal & Unbounded Append via Unsanitized `AGENT` / `LESSON` in Hooks**
   - **Location:** `hooks/session-start.sh:5,16` and `hooks/stop.sh:5-6,10,14-29`
   - **Observation:** `AGENT="${1:-fury}"` is interpolated directly into `MEM_FILE="$REPO_ROOT/.agents/memory/${AGENT}.md"` without character validation. Passing `../` or nested paths reads (`head -n 60`) or creates/appends arbitrary `.md` files outside `.agents/memory/`. Additionally, `hooks/stop.sh:27-29` appends `LESSON` verbatim without newline stripping or enforcing the 200-line cap defined in `.team/constitution.md:45`.
   - **Concrete Fix:** Enforce `[[ "$AGENT" =~ ^[a-z0-9-]+$ ]] || { echo "Invalid agent name" >&2; exit 1; }` in both hooks; collapse newlines in `LESSON` (`tr '\n' ' '`); check `wc -l < "$MEM_FILE"` in `hooks/stop.sh` and warn/truncate or rotate when >200 lines.

2. **Writable `.agents/hq` Symlink Exposes Central HQ to Cross-Repo Mutation**
   - **Location:** `bin/marvels:48-49`
   - **Observation:** `ln -sfn "$HQ_ROOT/.agents" "$REPO_ROOT/.agents/hq"` symlinks the entire Central HQ `.agents` directory into every attached repo. Any agent or script writing under `.agents/hq/` (or writing to `.agents/hq/memory/` by mistake) mutates Central HQ directly across all repos.
   - **Concrete Fix:** Add a pre-write guard in `hooks/stop.sh` ensuring resolved `MEM_DIR` (`cd "$MEM_DIR" && pwd -P`) does not start with `$HQ_ROOT/.agents`, and document/enforce `.agents/hq/` as strictly read-only in `adapters/AGENTS.md` (or symlink individual read-only `ROLE.md` / `agents/` subdirs instead of the parent `.agents/`).

3. **Unquoted Cron Command Path & Silent Overwrite of Unreviewed Weekly Briefs**
   - **Location:** `scripts/install-weekly-cron.sh:6,8` and `scripts/weekly-refresh.sh:10,14-26`
   - **Observation:** `CRON_LINE="0 9 * * 0 $HQ_ROOT/scripts/weekly-refresh.sh >> $HQ_ROOT/.team/inbox/weekly-refresh.log 2>&1"` leaves `$HQ_ROOT` unquoted; spaces or metacharacters in `$HQ_ROOT` break cron execution or cause unintended shell word-splitting. In `scripts/weekly-refresh.sh:14`, `cat > "$INBOX_FILE"` unconditionally overwrites `.team/inbox/weekly-refresh.md` even if the prior week's `Status: pending_review` brief was never reviewed, and `weekly-refresh.log` grows without rotation.
   - **Concrete Fix:** Quote `"$HQ_ROOT/scripts/weekly-refresh.sh"` and `"$HQ_ROOT/.team/inbox/weekly-refresh.log"` inside `CRON_LINE`; in `scripts/weekly-refresh.sh`, archive any existing `pending_review` brief to `.team/inbox/weekly-refresh-${WEEK_ID}.md` (or `.team/archive/`) before writing a new one, and cap/rotate `weekly-refresh.log`.

---

### P1 — High-Impact Bugs, Validation & Packaging Gaps

4. **Legacy `vikram` Alias & Destructive/Incomplete `cmd_detach` Cleanup**
   - **Location:** `bin/marvels:15,118-127`
   - **Observation:** `bin/marvels:15` still checks `INVOKED_AS = "vikram"` (legacy Sutra AI name), conflicting with `.team/board.md:5` ("Zero old non-Marvel agent names in active roster") and `install.sh:11-12` (which only links `marvels` and `fury`). In `cmd_detach()` (`bin/marvels:118-123`), `grep -q "Marvels HQ"` deletes `CLAUDE.md`, `GEMINI.md`, or `.cursor/rules/marvels.mdc` if a user's custom file happens to mention "Marvels HQ". Moreover, `cmd_detach` never removes the entries it added to `.git/info/exclude` (`bin/marvels:69,75,79,83,86-88`), leaving Git silently ignoring `AGENTS.md`/`CLAUDE.md` after detach.
   - **Concrete Fix:** Remove `"vikram"` from `bin/marvels:15`; add a unique marker comment (e.g. `<!-- marvels-hq-adapter -->`) to `adapters/*` and match that exact marker in `cmd_detach`; remove adapter lines from `.git/info/exclude` during `cmd_detach`.

5. **`install.sh` Does Not `chmod +x` `scripts/*.sh`**
   - **Location:** `install.sh:9` vs `scripts/install-weekly-cron.sh:6`
   - **Observation:** `install.sh:9` sets `+x` on `bin/marvels`, `hooks/session-start.sh`, and `hooks/stop.sh`, but omits `scripts/weekly-refresh.sh`, `scripts/install-weekly-cron.sh`, and `scripts/validate-hq.py`. If installed from an archive/npm package that strips mode bits, the cron job (`$HQ_ROOT/scripts/weekly-refresh.sh`) will fail with `Permission denied`.
   - **Concrete Fix:** Include `"$HQ_ROOT/scripts/weekly-refresh.sh"` `"$HQ_ROOT/scripts/install-weekly-cron.sh"` `"$HQ_ROOT/scripts/validate-hq.py"` in `install.sh:9`.

6. **Shallow Integrity Checks in `scripts/validate-hq.py`**
   - **Location:** `scripts/validate-hq.py:60-72`
   - **Observation:** Only checks for `"## My Persona"` and `"## 15."` / `"15. Activation"`, leaving sections `1`–`14`, `off-duty` status, `package.json` validity, `adapters/` presence, shell script syntax (`bash -n`), and legacy Sutra AI name leaks (`Sutra AI`, `Kavach`, `Rakshak`, `Arjun`, `Vajra`, `Kosha`, `Lipi`, `Shishya`) unchecked.
   - **Concrete Fix:** Extend `scripts/validate-hq.py` to assert all 15 section headings, validate `package.json` JSON + `adapters/*` existence, run `bash -n` on `bin/marvels`, `install.sh`, `hooks/*.sh`, and `scripts/*.sh`, and flag legacy non-Marvel names in active HQ files.

7. **False-Positive Board Grep in `hooks/session-start.sh` & Missing Smoke-Test Harness**
   - **Location:** `hooks/session-start.sh:11` and repository root (`package.json:14-27`)
   - **Observation:** `grep -E "^\|.*(in_progress|todo|blocked)"` matches any table row containing `todo` or `blocked` in *any* column (e.g., `Objective` or `Outcome` of a `done` row), rather than the `Status` column. Additionally, the repo has no automated smoke test (`scripts/test-hq.sh` or CI workflow) verifying `bin/marvels init/status/boot/detach` in an isolated temp git repo.
   - **Concrete Fix:** Filter specifically on the `Status` column (e.g., `awk -F'|' '$11 ~ /(in_progress|todo|blocked)/'`), and add a deterministic `scripts/test-hq.sh` smoke test in a temp git repo.

---

### P2 — Workflow & Governance Gaps

8. **Legacy Non-Marvel Branding in Central Reference & Existing Proposals**
   - **Location:** `.team/book/global-assets.md:1,5,13,25,29` and `.team/proposals/chaos-security-threat-modelling.md:7-8,15`
   - **Observation:** `.team/book/global-assets.md` still references `Sutra AI`, `Kosha`, `Lipi`, and `Vajra`. `.team/proposals/chaos-security-threat-modelling.md` still references `Kavach`, `Rakshak`, `Arjun`, `Vajra`, and `Shishya`.
   - **Concrete Fix:** Update `.team/book/global-assets.md` and `.team/proposals/*.md` to Marvels HQ roles (`Professor X`, `Wong`, `Black Widow`, `Black Panther`, `Thor`, `Hulk`, `Jarvis-Lite`).

9. **Incomplete Repo Scaffolding vs. Constitution & Limited `Jarvis-Lite` Detection**
   - **Location:** `bin/marvels:63-65,100-104` vs `.team/constitution.md:13,52,61`
   - **Observation:** `cmd_init` creates `.team/board.md`, `meeting.md`, `log.md`, and `book/INDEX.md`, but omits `.team/proposals/` and `.team/performance.md` referenced by `.team/constitution.md:52,61`. `cmd_status` (`bin/marvels:100-104`) only checks `command -v ollama`, missing `llama-cli`/`llama-server` (`llama.cpp`), `vllm`, or `LM Studio` listed in `.team/constitution.md:13`.
   - **Concrete Fix:** Create `.team/proposals/` (with `.gitkeep`) in `cmd_init` and extend `cmd_status` to check `ollama`, `llama-server`, and `vllm`.

10. **`package.json` Missing `scripts` & `engines` Metadata**
    - **Location:** `package.json:1-28`
    - **Observation:** No `"scripts"` (`validate`, `test`) or `"engines"` (`node` / `python3` / `bash` expectations) are declared.
    - **Concrete Fix:** Add `"scripts": { "validate": "python3 scripts/validate-hq.py" }` to `package.json` (and document Python 3 + Bash requirements).
