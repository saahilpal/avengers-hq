---
name: tailwind-v4-modern-css
description: Build platform-native CSS with Tailwind v4 @theme tokens, @container queries, CSS Anchor Positioning, native dialog/popover, and field-sizing. Do NOT use legacy JS layout polyfills.
---

# tailwind-v4-modern-css

## When to Use
Styling modern web UIs, responsive components, modals, tooltips, popovers, or forms.

## When Not to Use
Backend services or legacy IE/non-CSS environments.

## Steps
1. Define design tokens in CSS via Tailwind v4 `@theme` (P3 colors, `color-mix()`, spacing) instead of bloated JS configs.
2. Use `@container` queries for modular components instead of viewport `@media` hacks.
3. Prefer platform-native `<dialog>`, `popover`, CSS Anchor Positioning (`anchor()`), `field-sizing: content`, and `:user-invalid` before JS libraries.
4. Respect `@media (prefers-reduced-motion: reduce)` for all transitions.

## Common Mistakes
- Shipping Popper.js or JS auto-resize scripts when native Popover/Anchor/`field-sizing` works (why: adds bundle bloat and layout bugs).

## How to Check
Inspect computed styles/DOM in headless browser across `1440x900` and `390x844` with zero overflow.

## Example
Popover menu uses `popover` + `position-anchor` + `@starting-style` with 0 JS positioning code.
