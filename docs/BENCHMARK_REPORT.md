# Before/After Benchmark Report

Date: 2026-12-18

## Real baseline (before build)

Fifteen real tasks were run before the BUILD changes using `gemini-4-hydrogen-low`
through the `agy` adapter. Each task used an isolated temporary Git repository,
network-disabled sandboxing, and a per-run `$0.05` cap. Aggregate estimated spend
was capped at `$0.50`; actual provider billing was not exposed by the CLI.

| Measure | Baseline |
|---|---:|
| Real tasks | 15 |
| Model-reported success | 0/15 (0%) |
| Deterministic verification pass | 15/15 (100%) |
| Estimated tokens | 26,307 |
| Estimated cost | $0.228972 |
| Median latency | 14.12s |
| Model | `gemini-4-hydrogen-low` |

The mismatch revealed a runner-classification defect: the CLI returned nonzero even
when it left a bounded verified diff. The harness now records
`model_exit_warning=true` and accepts that result only when verification passes and
at least one file changed.

Post-fix spot check: 1/1 real task passed with `model_exit_warning=true`, one bounded
changed file, and fresh Ruff/unittest verification. A full 15-task after run is
deferred until the typed-tool and role changes are integrated into the CLI path; the
baseline numbers above remain the comparison anchor.

## Conductor validation status

The first 10-task Conductor attempt is invalidated, not counted as an after score:
all calls used a configured `gemini-4-hydrogen-low` model with incompatible medium or
high effort and failed before inference. The adapter now normalizes low-model effort,
uses `accept-edits`/`--no-server` in the sandbox, records redacted attempt diagnostics,
and rejects zero-line diffs. A subsequent direct low-model call reached the model but
exceeded the bounded 45-second probe without output; the provider/account state is
therefore blocked for a valid 10-task after benchmark. No false success is reported.

## Synthetic before/after comparison

The following controlled comparison remains useful for isolating local harness
overhead, but is not the primary baseline.

## Method

Both runs used the same temporary clean Python repository, the same 10 repetitions,
the same goal (`Add a small unit-tested helper to app.py`), and a fake successful
model runner. This isolates workrig orchestration and verification overhead. It does
not measure model quality, provider latency, provider billing, or real token usage.

The after run includes the new SQLite lifecycle event write. Token and cost values
remain the existing character-based heuristic because the fake runner reports no
provider usage metadata.

## Results

| Metric | Before | After | Change |
|---|---:|---:|---:|
| Synthetic success rate | 10/10 (100%) | 10/10 (100%) | No regression |
| Median orchestration latency | 0.617s | 0.609s | -0.008s (-1.3%) |
| Min/max latency | 0.603 / 0.633s | 0.602 / 0.616s | Within run noise |
| Median prompt size | 3,330 chars | 3,330 chars | Unchanged |
| Estimated tokens/run | 833 | 833 | Unchanged |
| Estimated cost/run | $0.001666 | $0.001666 | Unchanged |
| Lifecycle telemetry | 0 events | 10 model-attempt events | Added |

## Interpretation

The change adds observability without changing the prompt budget or synthetic
success path. The small latency difference is not a claimed optimization. Real
before/after quality, cost, and latency comparisons remain blocked until supported
CLIs expose normalized provider usage and a versioned fixture task corpus is added.

## Next measurement gate

Run the same corpus with real supported CLIs in a controlled environment and record
provider input/output/cache tokens, wall-clock latency, verification result, rollback
result, and failure class. Do not compare model tiers using estimated tokens when
provider usage is available.
