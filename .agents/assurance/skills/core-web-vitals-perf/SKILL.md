---
name: core-web-vitals-perf
description: Enforce Core Web Vitals budgets (LCP <= 2.5s, INP <= 200ms, CLS <= 0.1) with fetchpriority, aspect-ratio reservation, and main-thread budgeting. Do NOT skip browser measurement.
---

# core-web-vitals-perf

## When to Use
Auditing or optimizing production web pages for Core Web Vitals before release.

## When Not to Use
Backend-only APIs or CLI tools.

## Steps
1. **LCP (<= 2.5s):** Set `fetchpriority="high"` on hero images, use AVIF/WebP + `srcset`, and inline critical CSS.
2. **CLS (<= 0.1):** Declare explicit `width`/`height` or `aspect-ratio` on images/embeds and reserve container space.
3. **INP (<= 200ms):** Break up long main-thread tasks (>50ms) and offload heavy work from click handlers.
4. Measure live metrics in Playwright / Chrome DevTools on throttled mobile + desktop viewports.

## Common Mistakes
- Lazy-loading the hero LCP image (`loading="lazy"`) or omitting image dimensions (why: spikes LCP and CLS).

## How to Check
Run Chrome DevTools / Playwright CWV trace and assert `LCP <= 2500ms`, `CLS <= 0.1`, `INP <= 200ms`.

## Example
Removing `loading="lazy"` and adding `fetchpriority="high"` + `aspect-video` cuts LCP from 3.4s to 1.6s and CLS to 0.01.
