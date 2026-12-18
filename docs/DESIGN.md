# Phase 2 Design

## Design target

Make workrig the smallest trustworthy coding-agent harness: a deterministic control
plane around interchangeable model CLIs, isolated worktrees, typed policy/tool
boundaries, durable enough run state, and an eval loop that can prove changes help.
The default path should remain cheap and synchronous.

## Team and model routing

| Responsibility | Default execution | Why |
|---|---|---|
| Harness/platform | Deterministic Python; frontier model only for complex design review | Queues, state, policy, sandboxing, and accounting should not require inference |
| Router/planner | Fast model or deterministic route; structured output | Low cost; only escalates when confidence/risk is low |
| Implementation worker | Fast model for routine edits; frontier after failure or high-risk classification | Existing cascade already supports this |
| Reviewer/security | Deterministic lint/tests/diff gates, plus one frontier critic when requested/high risk | Independent review has value; an unbounded debate does not |
| AI researcher/evals | Offline frontier experiments and fixture analysis | Proposes prompt/skill/routing changes; never auto-edits core code |
| Docs/community | Fast model grounded in verified files | Low-cost release and onboarding work |

Options rejected: one frontier model for every step (cost), a large fixed team
(coordination/token waste), and autonomous peer handoffs (non-reproducible control).
Agent handoffs use a contract: goal, owned files, plan, risk flags, verification
command, structured artifact, and status (`passed`, `blocked`, `escalate`).

## Harness and management

Options:

- In-memory loop: lowest complexity, poor crash recovery.
- External queue/workflow service: strongest durability, high install/ops cost.
- SQLite-backed local queue plus append-only events: modest complexity and durable
  local runs.

Choice: SQLite queue/events. Extend the existing blackboard with phase events,
attempt IDs, prompt hash, failure class, input/output token counts, and timestamps.
Keep worktree writes isolated and deterministic. Retry only on typed transient
failures, with exponential backoff and a hard budget. Checkpoint after planning,
model attempt, policy gate, verification, and review. Human gates pause on blast
radius, new dependencies, network permissions, protected-test escalation, or
uncertain merge.

Observability reports success rate, verification-pass rate, rollback rate, p50/p95
latency, input/output/cache tokens, estimated/provider cost, retries, and failure
class. Redact prompts, tool output, paths outside the worktree, and secrets.

## Tool calling and MCP

Options:

- Keep CLI-specific tool semantics: lowest code, poor portability and validation.
- Add an internal typed tool registry: moderate code, strong policy and testing.
- Adopt a full MCP runtime immediately: broad interoperability, larger trust and
  dependency surface.

Choice: internal typed registry first, with an optional MCP adapter later. Each tool
declares name, JSON input schema, read/write/network permissions, timeout, idempotency,
and secret policy. Validate before invocation, normalize errors, cap output bytes,
and retry only idempotent transient failures. Parallel calls are allowed only when
schemas declare no write conflict. MCP processes run in a sandbox with explicit
allowlists; no server is trusted merely because it is popular.

## Workflow and orchestration

Default workflow:

```text
goal → route/context → structured plan → one worker → policy gate
     → deterministic verification → optional one-shot critic → result/rollback
```

Use orchestrator–worker fan-out only for explicit disjoint subtasks. The shared
blackboard stores artifacts and events, not mutable concurrent file writes. Conflicts
are resolved deterministically: reject overlapping ownership, pause for approval, or
re-run a synthesis worker against both artifacts. Swarm, recursive hierarchy, and a
general event bus are deferred because their latency/complexity is not justified by
the current local product.

Declarative workflows should be TOML/JSON with typed phases, dependencies, budgets,
permissions, and approval gates. The first implementation should support the current
single-run and parallel modes rather than inventing a second execution engine.

## Self-improvement and evals

Build a versioned fixture corpus of representative tasks: safe feature, failing test
repair, security-sensitive edit, dependency request, protected-test escalation,
parallel disjoint changes, and rollback. Capture expected files, tests, policy result,
and acceptable artifact shape. Measure pass@1, pass after retry, regression rate,
tokens, cost, latency, and unsafe-action escapes.

Failure logs use a fixed taxonomy: routing, context, model, tool/schema, policy,
verification, merge, timeout, environment, and documentation. The AI researcher may
submit a prompt/skill/routing proposal with before/after eval evidence. A proposal
cannot modify core code automatically; it requires review and a full regression run.

## Token efficiency

1. Keep the system prefix static for provider prefix caching.
2. Retrieve bounded context slices and lessons; never stuff the repository.
3. Lazy-load at most three relevant skills, deduplicated by name/purpose.
4. Summarize old tool output and keep concise structured errors.
5. Route deterministic work without an LLM; use a fast tier for routine planning.
6. Enforce input/output token and USD caps before each attempt.
7. Record actual provider usage when available; label estimates otherwise.

The budget decision is explicit: a critic is enabled only for high-risk work or when
`--review` is requested. Extra calls must earn their cost through higher fixture
success or lower rollback/regression rates.

## Rollout order and trade-offs

1. Telemetry/event schema and benchmark fixtures: unlocks measurement with low risk.
2. Typed tool contracts and network permission defaults: reduces trust-boundary risk.
3. Structured plan artifact and resume checkpoints: improves reliability and DX.
4. Curated skill registry/import process: improves supply-chain confidence.
5. Release docs, CI, examples, and demo tasks: improves adoption.
6. Optional MCP adapter and durable remote queue only after local metrics justify it.

This ordering deliberately rejects feature-count growth before the baseline can prove
reliability, cost, and safety improvements.

