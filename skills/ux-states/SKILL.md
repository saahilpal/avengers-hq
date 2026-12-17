---
name: ux-states
description: Implement loading, empty, error, disabled, and success UI states.
---

# ux-states

## When to Use
Any screen or async UI interaction.

## When Not to Use
Static non-interactive text.

## Steps
1. Read target state/files before acting.
2. Run: `npx playwright test --grep states`
3. Verify output before reporting.

## Typical AI Mistakes
- Only building the happy path state.

## Check
All 5 UI states tested and reachable.
