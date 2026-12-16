# Skill Proposal: Modular Authorized Red-Team & Gap-Hunting Ops (`chaos-punisher-redteam-ops`)

> **STRICT AUTHORIZATION POLICY:** Lab, local repo, and explicit written human-approved scopes only. Never run offensive payloads against external/unauthorized systems, never bypass auth/CAPTCHAs, and never install external tools without human approval.

## 1. Problem It Solves
Standard security reviews and static linters often miss chained real-world attack paths—such as shell/hook path traversal, symlink trust-boundary escapes, CI/CD workflow injection, auth/session flaws, and indirect prompt injection via untrusted scraped data. Adapting `SnailSploit/Claude-Red`'s modular skill taxonomy into a structured, authorized-scope checklist gives Chaos (`Punisher`) a repeatable methodology to find and prove gaps before release without ad-hoc guesswork or unsafe scanning.

## 2. Intended Users
- **Primary:** `Punisher` (Chaos — Authorized Offensive Security & Gap-Hunter).
- **Secondary (with `.team/board.md` approval):** `Black Widow` (Chaos — Threat Modelling), `Black Panther` (Assurance — Security Release Veto), `Thor` (Forge — Remediation & Hardening).

## 3. Inputs and Outputs
- **Inputs:**
  - Written authorization & explicit scope boundary (target repo path, local lab container/URL, or config set) logged on `.team/board.md`.
  - Target codebase, CLI/hook scripts, CI/CD workflows, auth/API specs, dependency manifests, and `.team/constitution.md`.
- **Outputs:**
  - Prioritized Gap & Security Audit in `.team/inbox/punisher.md` (`Status | Summary <=5 lines | Artifacts/Paths | Evidence/URLs | Open Risks/Unknowns`).
  - Ranked `P0`/`P1`/`P2` findings with exact `file:line`, minimal non-destructive reproduction/verification steps, and concrete remediation patches.

## 4. Dependencies
- Local deterministic inspection tools only (`git`, `rg`, `bash -n`, `python3`, `scripts/validate-hq.py`).
- Reference taxonomy: `SnailSploit/Claude-Red` (`https://github.com/SnailSploit/Claude-Red`, cataloged in `.team/book/global-assets.md`), adapted into **non-weaponized audit checklists** across 6 modules:
  1. **CLI, Hooks & Trust Boundaries** (path traversal, symlink escapes, unquoted vars, env/cron injection).
  2. **Auth, Session & Access Control** (IDOR, JWT/OAuth misconfigurations, privilege boundaries).
  3. **Input, Parser & Injection Surfaces** (SQLi/XSS/SSRF/command-injection code-path audits).
  4. **CI/CD, Supply Chain & Packaging** (unpinned actions, script permissions, secret exposure, lockfile drift).
  5. **Container, Cloud & Runtime Config** (least-privilege IAM, metadata exposure, open ports/volumes).
  6. **Agentic & LLM Guardrails** (untrusted-input quarantine, indirect prompt injection, tool-abuse limits).
- Optional `Jarvis-Lite` (`low` mode) for deterministic file/log triage (every output verified by `Punisher`).

## 5. Permissions
- **Read:** Target repo files, scripts, CI/CD configs, manifests, and `.team/` governance docs.
- **Write:** `.team/inbox/punisher.md`, `.team/proposals/`, and `.agents/memory/punisher.md` only.
- **Prohibited:** External/unauthorized network scanning, weaponized exploit generation, bypassing CAPTCHAs/access controls, modifying production code without a `.team/board.md` implementation task, or installing packages/tools without human approval.

## 6. Risks
- **Scope Creep / Unauthorized Testing:** Running checks outside the approved local repo or lab. *Mitigation:* Hard pre-flight gate requiring explicit scope entry on `.team/board.md`; immediate circuit-breaker halt on ambiguity.
- **False Positives or Vague Reports:** Flagging theoretical issues without `file:line` proof. *Mitigation:* Require exact `file:line` citation and a deterministic verification check for every finding.
- **Unsafe Artifact Generation:** Staging raw secrets or functional exploit payloads in `.team/inbox/`. *Mitigation:* Redact secrets immediately and stage defensive verification/remediation specs only.

## 7. How It Will Be Evaluated
- **Zero Scope Violations:** 100% of audits strictly confined to authorized local/lab targets with documented `.team/board.md` scope.
- **Signal-to-Noise Ratio:** ≥90% of `P0`/`P1` findings accepted as valid by `Black Panther` (Assurance) and `Iron Man`/`Thor` (Forge), with exact `file:line` and actionable fixes.
- **Efficiency:** Tier 0/1 triage offloaded cleanly where safe; full audit completed within the assigned step budget.
