# Skill Proposal: Resilience & Fault-Injection Testing (`chaos-resilience-testing`)

## 1. Problem It Solves
Distributed workflows, APIs, and multi-agent pipelines fail unpredictably under timeouts, rate limits, malformed payloads, disk/memory pressure, and out-of-order retries when resilience is not tested systematically.

## 2. Intended Users
- Primary: `Rudra` (Chaos).
- Secondary (with `.team/board.md` permission): `Tejas` (Forge), `Maanak` (Assurance).

## 3. Inputs and Outputs
- **Inputs:** Target service/CLI/pipeline, SLA/timeout assumptions, retry/idempotency rules, and isolated test environment config.
- **Outputs:** Fault-Injection Test Plan & Execution Report (fault class, expected degraded behaviour, observed exit codes/logs, recovery verification).

## 4. Dependencies
- Local isolated test harness (`pytest`, `vitest`, CLI runners, or mock fault-injection wrappers). No external/live production targets.

## 5. Permissions
- Read/execute access inside isolated local test environments/worktrees; write access to `.team/inbox/<agent>.md` and test artifacts. Explicit human approval required for any live/staging environment testing.

## 6. Risks
- Flaky or destructive tests polluting shared workspaces. Mitigation: mandatory isolated worktree/test sandbox and bounded step/timeout budgets.

## 7. How It Will Be Evaluated
- Reproducibility of injected faults (100% deterministic or explicitly flagged `unknown`), verified graceful degradation/recovery, and zero workspace pollution.
