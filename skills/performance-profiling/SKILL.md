---
name: performance-profiling
description: Profile CPU, memory, and query bottlenecks with cProfile or benchmarks before optimizing.
---
1. Measure baseline latency/memory with `cProfile`, `timeit`, or `EXPLAIN QUERY PLAN` first.
2. Fix the largest measured bottleneck (N+1 queries, repeated disk I/O, O(n^2) loops).
3. Re-measure after the change to prove the speedup without sacrificing readability.
