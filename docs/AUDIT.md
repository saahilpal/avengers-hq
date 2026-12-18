# Phase 0 Audit

Date: 2026-12-18  
Repository: `saahilpal/workrig`  
Commit audited: `2cbd1136ff15c2f847668f756eeab9a181259e47`  
Audit mode: read-only inspection plus isolated temporary benchmark repositories

## Scope and worktree state

This audit was performed before implementation changes. The starting worktree was
already dirty on `main`; those edits were not modified:

- Modified: `README.md`, `package.json`, `workrig/cli.py`, `workrig/lessons.py`,
  `workrig/orchestrator.py`, `workrig/runner.py`, `workrig/worktree.py`
- Untracked: `config/agents.toml`, `tests/test_agents.py`, `workrig/agents.py`

The baseline therefore describes the checked-out working tree, not only the last
commit. No production or test files were changed for this phase.

## Architecture map

### Harness and entry points

- `bin/workrig` launches the Python CLI.
- `workrig/cli.py` exposes `run`, `parallel`, `status`, `rollback`, `resume`,
  `lessons`, and specialized-agent inspection commands.
- `workrig/orchestrator.py` builds a task packet, selects an agent and up to three
  skills, creates an isolated worktree, invokes the runner, applies a diff gate,
  verifies the result, optionally performs one cross-model review, and records the
  outcome.

### Agent definitions and routing

- `config/agents.toml` defines 14 domain agents, preferred model tiers, keywords,
  skills, prompts, and internet policy.
- `workrig/agents.py` loads this registry and deterministically routes a goal by
  keyword/domain overlap. Ties have a backend bias.
- `config/model_routes.toml` maps `fast` and `frontier` tiers to `agy` and `codex`,
  with timeouts, turn limits, effort, estimated token rates, and a USD cap.

### Tool calling and policy

- `workrig/runner.py` invokes external CLIs as subprocesses, builds clean
  environments, applies CLI-specific sandbox flags, handles timeouts, cold-start
  cascades, spend accounting, and optional review.
- `workrig/policy_hook.py` enforces pre-tool denials, secret stripping, circuit
  breakers, protected-test snapshots, post-turn diff limits, and single-use pause
  receipts.
- There is no first-class typed tool registry, schema validator, MCP transport, or
  tool-result normalization layer. External CLIs own tool semantics.

### Workflow, isolation, and state

- `workrig/worktree.py` owns git worktree creation, branch naming, shadow snapshots,
  process-group termination, hashline edits, and rollback to
  `refs/workrig/pre/<run_id>`.
- `workrig/orchestrator.py` supports one primary task and disjoint parallel
  subtasks, with a merge/conflict check and deterministic verification.
- `workrig/blackboard.py` stores runs, subtasks, scorecards, and lesson FTS data in
  SQLite WAL mode. The schema has spend, token, USD, and elapsed fields, but the
  current runner estimates tokens from character counts rather than recording
  provider usage.
- `workrig/lessons.py` stores short lessons in `.workrig/lessons.jsonl`, indexes
  them with FTS5/BM25, expires them, and supports helpful/harmful reinforcement.

### Context, skills, and configuration

- `workrig/context_slice.py` uses `rg`, AST inspection, callers, and tests to build
  bounded 150–400 line context slices.
- `skills/*/SKILL.md` contains 37 concise local playbooks. Selection is FTS5-based,
  limited to three, and can include the selected agent's preferred skills.
- `config/policy.toml` defines denied paths/commands, blast-radius caps, circuit
  breaker thresholds, and environment stripping rules.
- `.workrig/` and `.synap/` are local state stores and are not part of the public
  product surface documented for contributors.

### Tests and docs

- Tests are standard-library `unittest` in `tests/test_workrig.py` and
  `tests/test_agents.py`.
- The README documents the CLI and a compact architecture summary.
- There is no CI workflow, changelog, security policy, contributor guide, issue/PR
  templates, benchmark suite, eval corpus, license file, or generated API docs in
  the repository tree.

## Baseline measurements

| Measure | Result | Method and qualification |
|---|---:|---|
| Tests | 17/17 passed | `python3 -m unittest discover -s tests -v`; 8.60s wall time |
| Lint | Pass | `ruff check .` |
| Python | 3.15.0 | Local interpreter |
| Production/test code size | 3,528 lines including skill Markdown | `wc -l` across `workrig`, `tests`, and `skills`; directional only |
| Real-model success rate | Not measurable | No completed provider runs are present in `.workrig/blackboard.db`; no eval task set exists |
| Real-model token usage | Not measurable | No provider usage metadata; current estimate is `(prompt + stdout)/4` characters |
| Real-model cost | Not measurable | Route rates exist, but they are estimates and no real scorecards are stored |
| Real-model latency | Not measurable | No completed real-model scorecards are stored |
| Synthetic success rate | 10/10 (100%) | Temporary clean repo, fake successful runner, deterministic verification |
| Synthetic orchestration latency | 0.603s min / 0.617s median / 0.633s max | Same 10-run benchmark; excludes model time |
| Synthetic prompt size | 3,330 chars median and max | Same typical-task benchmark; about 833 estimated tokens |
| Synthetic estimated cost | $0.001666/run; $0.016660 total | Existing fast-tier rate applied to the character heuristic, not provider billing |
| Test coverage | Not measured | `coverage` is unavailable and no coverage configuration exists |
| Agent registry | 14 agents | Loaded from `config/agents.toml`; all currently enable internet access |
| Skills | 37 local playbooks | `skills/*/SKILL.md` |
| Persistent historical runs | 0 | `runs`, `subtasks`, and `scorecard` are empty in the checked-out `.workrig/blackboard.db` |

The synthetic result is a harness-health baseline only. It must not be presented
as an LLM task-quality or production cost benchmark until a fixture corpus and
provider usage adapters exist.

## Top 10 weaknesses, ranked by impact

1. **No trustworthy end-to-end evaluation or telemetry.** Real success rate,
   provider tokens, cost, and latency are unknown; estimated tokens are a character
   heuristic. This prevents proving improvements and makes the USD cap advisory.
2. **Internet-enabled agents expand the trust boundary by default.** Every registry
   agent has internet access; for Codex this selects `danger-full-access` under the
   current runner path. The policy needs explicit per-tool/network permissions and
   safer defaults.
3. **No typed tool/MCP contract layer.** Tool schemas, argument validation,
   permissions, retries, idempotency, and normalized errors are delegated to three
   different CLIs, limiting portability and predictable recovery.
4. **Model routing is keyword-only.** It has no confidence score, ambiguity path,
   task decomposition policy, or evidence-based route quality measurement. A wrong
   specialist can silently add irrelevant prompt/skill context.
5. **Parallel orchestration is narrow and file-centric.** It assumes disjoint file
   ownership and mergeability; there is no declarative workflow graph, shared
   blackboard protocol, dependency edge, conflict resolution strategy, or durable
   queue for long-running work.
6. **Recovery/checkpoint semantics are incomplete.** Shadow snapshots and rollback
   exist, but retry state, prompt versions, tool receipts, and resumable task
   checkpoints are not a durable event log. Process death can lose useful context.
7. **Security policy is not independently tested as a threat model.** There are
   useful deny rules and hooks, but no fuzzing/adversarial suite for path traversal,
   symlinks, shell injection, malicious repo config, prompt injection, or network
   exfiltration.
8. **Skills have no provenance registry or supply-chain review.** Local skills are
   selected and injected, but source, license, maintenance, network calls, shell
   execution, and secret access are not recorded in a reviewable inventory.
9. **Developer experience is not release-ready.** The README lacks a one-line
   product promise, demo, architecture diagram, alternatives benchmark, examples,
   contribution path, support policy, and install/test CI. There is also no license
   file despite package metadata declaring MIT.
10. **Tests cover internal mechanics, not user journeys.** The 17 tests are valuable
    unit/integration checks, but there is no golden task corpus, CLI subprocess smoke
    test against supported binaries, compatibility matrix, performance regression
    test, or coverage threshold.

## Phase 0 conclusion

The project already has a strong deterministic safety kernel—worktree isolation,
policy gates, rollback refs, bounded context, retries, and a small test suite. The
highest-ROI next step is measurement and trust-boundary hardening, followed by a
small typed tool/workflow surface and release-quality documentation. Adding more
agents or skills before those foundations would increase surface area without
making quality claims verifiable.

