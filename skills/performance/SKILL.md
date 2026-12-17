---
name: performance
description: Measure baseline latency/memory, fix top bottleneck, re-measure.
---

# performance

## When to Use
Slow paths, N+1 queries, or timeouts.

## When Not to Use
Before correctness tests pass.

## Steps
1. Read target state/files before acting.
2. Run: `python3 -m cProfile -s cumtime script.py | head -n 20`
3. Verify output before reporting.

## Typical AI Mistakes
- Micro-optimizing cold paths without measurement.

## Check
Before/after benchmark shows measurable speedup.
