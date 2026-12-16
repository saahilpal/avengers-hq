# Skill Proposal: Accessibility & Heuristic Usability Verification (`design-accessibility-usability`)

## 1. Problem It Solves
Catches WCAG contrast failures, broken keyboard navigation, missing focus states, fragile ARIA misuse, and Nielsen usability heuristic violations before release.

## 2. Intended Users
- Primary: `Chitra` and `Kiran` (Design).
- Secondary (with board permission): `Tejas` (Forge), `Rakshak` / `Maanak` (Assurance).

## 3. Inputs and Outputs
- **Inputs:** UI components/pages, interaction specs, and (when available) live preview URL or Playwright/DevTools accessibility tree.
- **Outputs:** Pass/fail checklist across WCAG 2.1/2.2 AA (contrast, semantic HTML, keyboard/focus order, ARIA, reduced motion) and Nielsen's 10 Usability Heuristics, with severity ratings and `unknown` for untested runtime states.

## 4. Dependencies
- Optional `playwright-cli` / Chrome DevTools MCP for live DOM, contrast, and keyboard-focus inspection.

## 5. Permissions
- Read access to UI source, interaction specs, and test/preview environments.
- Write access to `.team/inbox/chitra.md` and `.team/inbox/kiran.md`.

## 6. Risks
- Treating automated linter checks alone as full accessibility compliance. Mitigation: require explicit keyboard-only and semantic-structure verification; flag unverified screen-reader behavior as `unknown`.

## 7. How It Will Be Evaluated
- Zero P0/P1 keyboard traps, missing focus indicators, or contrast failures in shipped core flows.
- 100% of reported checks distinguish automated/static inspection from live browser verification.
