---
name: motion-scroll-animations
description: Implement compositor-thread CSS scroll-driven animations, View Transitions, @starting-style, and Motion layout transitions. Do NOT animate layout properties.
---

# motion-scroll-animations

## When to Use
Adding micro-interactions, entry/exit transitions, scroll progress, or shared-element state transitions.

## When Not to Use
Static data tables or when `prefers-reduced-motion: reduce` disables non-essential motion.

## Steps
1. Prefer compositor-only properties (`transform`, `opacity`, `clip-path`) and CSS `animation-timeline: scroll()/view()`.
2. Use `document.startViewTransition()` with unique `view-transition-name` for smooth state/route morphs.
3. Use `@starting-style` for `<dialog>` / `popover` entry/exit animations without JS timers.
4. Always wrap or disable motion under `@media (prefers-reduced-motion: reduce)`.

## Common Mistakes
- Animating `top`/`left`/`width`/`height` or running `requestAnimationFrame` scroll listeners (why: triggers layout thrash and drops frames).

## How to Check
Verify 0 CLS and smooth 60fps compositor layers; test with `prefers-reduced-motion: reduce`.

## Example
Card expand uses `startViewTransition()` + `transform`/`opacity` and instant fallback for reduced motion.
