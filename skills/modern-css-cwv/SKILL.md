---
name: modern-css-cwv
description: Use Tailwind v4 @theme, @container queries, native dialog/popover, and Core Web Vitals (LCP/CLS/INP) budgets. Do NOT use for backend code.
---

# modern-css-cwv

## When to Use
Styling modern web UIs, modals/popovers, responsive components, or optimizing LCP/CLS/INP.

## When Not to Use
Backend APIs, CLI tools, or non-UI code.

## Steps
1. Prefer platform-native `<dialog>`, `popover`, `@container` queries, and Tailwind v4 `@theme` tokens before JS polyfills.
2. Set `fetchpriority="high"` on LCP hero media and explicit `aspect-ratio`/dimensions to keep `CLS <= 0.1`.
3. Run: `npx playwright test --grep "ui|cwv"`

## Typical AI Mistakes
- Shipping heavy JS positioning libraries when native Popover/Anchor works, or lazy-loading LCP hero images.

## Check
`LCP <= 2.5s`, `CLS <= 0.1`, `INP <= 200ms`, zero console/layout errors.
