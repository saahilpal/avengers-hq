---
name: ui-craft-a11y
description: Design user flows, edge states, design tokens, and WCAG AA accessibility checks for UI components and pages.
---

# ui-craft-a11y

## When to Use
Building or reviewing any frontend UI, form, layout, or design system.

## When Not to Use
Backend-only scripts, CLI tools, or database migrations.

## Steps
1. **Map empty, loading, error, and success states before styling.** *Why:* Most UI bugs live in non-happy states.
2. **Use semantic HTML, keyboard focus order, and >=4.5:1 contrast.** *Why:* Avoids inaccessible clickable divs.
3. **Verify live rendered DOM and ARIA snapshots, not just CSS files.** *Why:* Static CSS review misses layout overlap.

## Common Mistakes
Hardcoding colors instead of tokens; skipping keyboard navigation.

## How to Check
0 WCAG AA violations and clean keyboard tab flow.

## Example
Check form error announcement with `aria-describedby` and visible focus ring.
