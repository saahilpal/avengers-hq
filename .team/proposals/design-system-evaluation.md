# Skill Proposal: Design System Evaluation & Anti-Slop Audit (`design-system-evaluation`)

## 1. Problem It Solves
Eliminates visual inconsistency, ad-hoc CSS/token drift, cluttered layouts, and generic "AI-slop" UI patterns across Sutra AI interfaces.

## 2. Intended Users
- Primary: `Chitra` (Design — Design Systems, Visual Quality, Accessibility).
- Secondary (with board permission): `Kiran` (Design), `Tejas` (Forge).

## 3. Inputs and Outputs
- **Inputs:** Design tokens, component definitions, UI source files/CSS, and rendered screenshots or DOM snapshots.
- **Outputs:** Structured design-system audit report covering token adherence, typographic/grid hierarchy, spacing consistency, component reuse, and concrete, prioritized remediation diffs.

## 4. Dependencies
- Target repo frontend files; optional headless browser/screenshot tool (`playwright-cli` or Chrome DevTools) if rendered verification is required.

## 5. Permissions
- Read access to frontend code, design tokens, and UI specs.
- Write access to `.team/inbox/chitra.md` and design-system docs within approved scope.

## 6. Risks
- Subjective taste critiques without actionable criteria, or missing runtime layout defects when reviewing static code only. Mitigation: anchor every finding to explicit token/grid rules and mark unrendered checks as `unknown`.

## 7. How It Will Be Evaluated
- Zero ad-hoc/un-tokenized colors, spacing, or typography in audited components.
- Every audit finding cites exact `file:line` or component token and provides a deterministic fix.
