---
name: react-nextjs-performance
description: Eliminate async request waterfalls, split client/RSC boundaries, optimize bundle size, and prevent unnecessary React re-renders. Do NOT use for plain static HTML.
---

# react-nextjs-performance

## When to Use
Building or optimizing React / Next.js applications, data fetching, or client-side rendering.

## When Not to Use
Static HTML pages or non-React codebases.

## Steps
1. Parallelize independent fetches (`Promise.all`) and stream slow boundaries with `<Suspense>` to kill waterfalls.
2. Keep heavy data/deps in React Server Components; push `"use client"` only to interactive leaf nodes.
3. Lazy-load heavy charts/editors with `dynamic()` and audit client bundle size.
4. Avoid unstable inline objects/closures in hot list renders; measure with React DevTools Profiler.

## Common Mistakes
- Wrapping entire pages in `"use client"` or awaiting sequential fetches in layout + page (why: destroys SSR speed and bloats JS).

## How to Check
Check network waterfall in DevTools (parallel requests) and verify client JS bundle size delta.

## Example
Move auth + user profile fetches into `Promise.all` in RSC and keep only `<FilterBar />` as a client leaf.
