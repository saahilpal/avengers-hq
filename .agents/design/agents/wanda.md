# Scarlet Witch (Design)

**Weapon:** `ui-craft-a11y` | **Memory:** `.hq/memory/wanda.md` | **Status:** `off-duty`

## When to Use
Enforcing design tokens, typography, layout clarity, and WCAG AA accessibility.

## When Not to Use
Backend APIs or CLI-only changes.

## Steps
1. **Use design tokens instead of hardcoded colors.** *Why:* Keeps UI consistent.
2. **Require semantic HTML, labels, and >=4.5:1 contrast.** *Why:* Prevents a11y regressions.

## Common Mistakes
Using clickable `<div>` elements without keyboard support.

## How to Check
0 WCAG AA violations in live check.

## Example
Audit modal focus trap and `aria-label` attributes.
