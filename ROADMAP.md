# 90-Day Roadmap

Priorities are ordered by evidence/ROI, not feature count.

## Days 0–30: prove the core

- Add a versioned fixture corpus and `workrig eval` command.
- Normalize provider usage from `agy`, `codex`, and `claude`; keep heuristic values
  explicitly labeled when unavailable.
- Add p50/p95 latency, pass-after-retry, rollback, and policy-escape reports.
- Add adversarial tests for path traversal, symlinks, shell injection, prompt
  injection, malicious repo config, and secret leakage.
- Resolve provenance/license/revision for every existing skill; remove or rewrite
  unlicensed duplicates.

Exit gate: reproducible real-provider baseline with no unknown measurement fields and
security regression tests passing.

## Days 31–60: make the harness pleasant

- Add structured plan artifacts and resumable checkpoints.
- Add typed internal tool contracts and an explicit network permission manifest.
- Add `workrig doctor`, human approval UX, and machine-readable run reports.
- Publish three flagship demos: safe feature implementation, failed-run rollback,
  and parallel disjoint changes with cross-model review.
- Add release automation, pinned CI actions, semantic tags, and a small contributor
  guide for skills/workflows.

Exit gate: first-success path under 60 seconds excluding model inference, stable CLI
smoke tests, and benchmark report on every release candidate.

## Days 61–90: extend only where measured

- Add an optional read-only GitHub MCP adapter behind least-privilege scopes.
- Add declarative workflow files for plan→execute→verify→review.
- Add a durable remote queue only if local demand demonstrates long-running or
  multi-user jobs; otherwise keep SQLite local.
- Publish comparative benchmarks against one single-agent baseline and one
  multi-agent baseline under equal inference budgets.
- Start community cadence: weekly changelog, monthly roadmap review, good-first-
  issues, office hours, and a public failure/eval summary.

Exit gate: measurable improvement in fixture pass rate or rollback rate at equal
inference budget, with no security or cost regression.
