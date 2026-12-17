---
name: frontend-react-next
description: Build accessible React and Next.js components, forms, and state flows with clean server/client boundaries.
---

# frontend-react-next

## When to Use
Building React/Next.js UI components, forms, hooks, or pages.

## When Not to Use
Backend APIs or Python CLI scripts.

## Steps
1. **Keep components small; push data fetching to server boundaries where supported.** *Why:* Reduces client bundle size and waterfalls.
2. **Handle loading, empty, and error states on every form/fetch.** *Why:* Prevents blank screens.
3. **Verify ARIA roles, labels, and keyboard submit/escape behavior.** *Why:* Ensures accessibility.

## Common Mistakes
Putting `useEffect` fetch loops everywhere; missing `<label>` on form inputs.

## How to Check
Build, lint, and accessibility checks pass.

## Example
Build accessible login form with inline validation errors and run `npm test`.
