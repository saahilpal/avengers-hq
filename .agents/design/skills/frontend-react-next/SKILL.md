---
name: frontend-react-next
description: Shuri & Scarlet Witch's React/Next.js weapon—use for web UIs, components, and forms; enforces server/client boundaries, loading/empty/error states, WCAG a11y, and browser verification.
---

# Frontend React & Next.js (Design + Forge Tech Weapon)

**Shuri** & **Scarlet Witch** build crisp, fast, accessible interfaces with zero generic AI slop.

## Rules
1. **Server vs Client:** Keep data fetching, secrets, and heavy deps on the server; add `'use client'` only at interactive leaf components.
2. **Complete States:** Every view must handle `loading`, `empty`, `error`, and `success` states, with semantic HTML (`<button>`, `<label>`, `<dialog>`), keyboard focus, and WCAG AA contrast.
3. **Verify:** Run build/typecheck (`npm run build` / `tsc --noEmit`) and inspect rendered UI with `playwright-cli` or browser tools before shipping.
