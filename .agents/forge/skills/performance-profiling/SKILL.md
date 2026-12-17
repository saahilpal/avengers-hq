---
name: performance-profiling
description: Profile CPU/memory hotspots, eliminate N+1 SQL queries, split bundles, and verify before/after benchmarks. Do NOT use before correctness tests pass.
---

# performance-profiling

## When to Use
Optimizing slow endpoints, high memory usage, database bottlenecks, or large client bundles.

## When Not to Use
Premature micro-optimization before correctness and tests pass.

## Steps
1. Measure baseline latency/CPU/memory with a reproducible benchmark (`cProfile`, `EXPLAIN ANALYZE`, profiler).
2. Fix the #1 bottleneck first (N+1 queries -> joins/batching, missing indexes, blocking sync I/O, large bundles).
3. Re-run the exact same benchmark and compare before vs after numbers.
4. Confirm all correctness tests still pass after optimization.

## Common Mistakes
- Guessing bottlenecks without profiling (why: wastes effort on 1% paths and adds complexity).

## How to Check
Attach raw before/after benchmark timings and `avengers verify` pass output.

## Example
`EXPLAIN ANALYZE` shows seq scan -> add composite index + batch query -> p95 drops from 420ms to 18ms.
