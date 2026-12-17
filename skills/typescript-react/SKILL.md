---
name: typescript-react
description: Write strict TypeScript/React components with proper state and keys.
---

# typescript-react

## When to Use
Editing .ts/.tsx/.jsx files.

## When Not to Use
Python-only backend tasks.

## Steps
1. Read target state/files before acting.
2. Run: `npx tsc --noEmit && npm test`
3. Verify output before reporting.

## Typical AI Mistakes
- Using any types or client-side fetch waterfalls.

## Check
tsc --noEmit and tests exit 0.
