---
name: accessibility
description: Enforce semantic HTML, keyboard navigation, focus rings, and ARIA.
---

# accessibility

## When to Use
Any interactive UI element or form.

## When Not to Use
Non-UI backend code.

## Steps
1. Read target state/files before acting.
2. Run: `npx playwright test --grep a11y`
3. Verify output before reporting.

## Typical AI Mistakes
- Div-as-button, missing labels, or invisible focus states.

## Check
Zero critical/serious axe violations.
