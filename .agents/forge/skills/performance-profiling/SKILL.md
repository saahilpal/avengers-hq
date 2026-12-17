---
name: performance-profiling
description: Profile CPU, memory, latency bottlenecks, N+1 queries, and caching with before/after benchmarks.
---

# performance-profiling

## When to Use
Optimizing slow endpoints, loops, database queries, or local LLM latency.

## When Not to Use
Premature micro-optimizing code that has never been measured.

## Steps
1. **Measure baseline latency/memory (`cProfile`, `time`, `EXPLAIN QUERY PLAN`) before editing.** *Why:* Never guess where time goes.
2. **Fix the biggest bottleneck first (N+1 queries, repeated disk reads, oversized models).** *Why:* In-process caching beats micro-tweaks.
3. **Re-measure after the edit and verify correctness tests still pass.** *Why:* Speedups that break behavior are regressions.

## Common Mistakes
Optimizing without benchmarks; caching mutable state without invalidation.

## How to Check
Before/after benchmark shows measurable latency or memory reduction with all tests green.

## Example
Switch `Jarvis-Lite` intake to `qwen2.5:3b` -> `4.3 tok/s` -> `68.2 tok/s` (`74.7s` -> `42.1s`).
