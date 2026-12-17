---
name: modern-css-cwv
description: Apply modern CSS (Popover, Dialog, Anchor, Container Queries) and optimize Core Web Vitals (LCP, INP, CLS).
---
1. Use native `<dialog>`, `popover`, and CSS Container Queries instead of heavy JS positioning libs.
2. Set `fetchpriority="high"` on LCP hero media and explicit `aspect-ratio`/dimensions to keep `CLS <= 0.1`.
3. Defer non-critical scripts and avoid layout-thrashing animations to keep `INP <= 200ms`.
