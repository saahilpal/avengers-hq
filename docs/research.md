# Primary Research Synthesis (Dec 2026)

## Sources & Evidence
1. **Anthropic — Building Effective Agents / Context Engineering (2025–2026)**
   - URL: `https://www.anthropic.com/research/building-effective-agents`
   - Claim: Augmented single-agent loops with crisp Agent-Computer Interfaces (ACI) and dynamic context curation beat complex multi-agent frameworks on most coding tasks.
   - Evidence: Internal SWE-bench / Claude Code engineering experience; warns against "context rot" in the middle of long windows.
2. **Cognition — Don't Build Multi-Agents (June 2025, refined 2026)**
   - URL: `https://cognition.ai/blog/dont-build-multi-agents`
   - Claim: Parallel independent coding agents sharing mutable state compound errors and conflict on style/edge cases. Writes must be single-threaded or strictly disjoint.
   - Evidence: Production Devin failure analysis.
   - **Contradiction**: Directly conflicts with Anthropic's *Multi-Agent Research System* (`https://www.anthropic.com/engineering/multi-agent-research-system`), which reported >90% improvement on open-ended research using parallel subagents. **Resolution**: Parallel fan-out wins for *read-only exploration* ("fans"), while *state-mutating code writes* ("chains") must stay single-threaded or disjoint-worktree isolated.
3. **SWE-agent (Princeton / NeurIPS)**
   - Claim: Custom ACI (bounded file views, search, edit validation) swings benchmark pass rates more than raw model swaps.
   - Evidence: SWE-bench Ablation studies.
4. **Aider — Repo Map & Edit Formats (2025–2026)**
   - URL: `https://aider.chat/docs/repomap.html`
   - Claim: AST/Tree-sitter repo maps within a strict token budget + `hashline`/search-replace edit formats prevent whole-file rewrites and whitespace patch failures.
   - Evidence: Aider Polyglot Benchmark across Python/JS/Go/Rust/C++.
5. **Claude Code & Codex CLI Sandboxing (2025–2026)**
   - Claim: Interactive approval ("consent fatigue") fails; deterministic `PreToolUse` hooks, `workspace-write` defaults with network disabled, and symlink/TOCTOU path resolution are required.
   - Evidence: CVE-2026-25725 (symlink/TOCTOU bypasses) & OpenAI Codex CLI sandbox docs.
6. **OpenHands — Runtime Risk & Ephemeral Sandboxes (2025–2026)**
   - URL: `https://openhands.dev`
   - Claim: Every terminal/tool action needs an immutable audit trail and bounded container/microVM isolation; unbound control ports cause RCE (CVE-2026-112346).

## Top 10 Ideas for `workrig` (Tied to Sources)
1. **Single-threaded worker + optional R=1 critic** (Cognition + Anthropic): Default to 1 worker in 1 worktree; allow parallel fan-out only on explicit disjoint files.
2. **Non-empty verified diff + task-specific acceptance checks** (Aider Polyglot / SWE-agent): Reject zero-edit no-op runs (`NO_CHANGE`), and verify each eval task with a before-fail/after-pass check.
3. **Hashline file reading & editing** (Aider/harness research): Tag lines with 3-hex content hashes on read; reject stale/whitespace-drifted edits before writing.
4. **Symlink-safe worktree containment + `internet_access=false` default** (Claude Code CVE-2026-25725 / Codex CLI): Resolve symlinks before path checks; disable network by default.
5. **Guaranteed terminal run state** (OpenHands / durable execution): `try/finally` in `orchestrate_run` guarantees `runs.status` never stays `RUNNING` on crash/timeout.
6. **Static prefix + bounded context slice + <=3 lazy skills** (Anthropic Context Engineering): Keep system prefix immutable for caching; prune unproven agent/skill bloat.
7. **Provider-reported token & latency telemetry** (OpenHands / Anthropic): Prefer real `usage` (`ollama`, etc.) and label heuristics explicitly.
8. **Deterministic circuit breakers** (OpenHands / SWE-agent): Halt on repeated identical calls or consecutive policy denials.
9. **Clean CLI error contracts** (SWE-agent ACI): Unknown `run_id` / invalid inputs return structured error + non-zero exit without tracebacks.
10. **Strict module/function size & reachability gate** (Clean architecture): Every file <=400 LOC, every function <=50 LOC, zero unreachable dead modules.
