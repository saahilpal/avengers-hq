# Phase 1 Research

Date: 2026-12-18  
Scope: agent-framework landscape, skills/MCP supply chain, orchestration patterns

Research was performed in parallel by three specialists, then checked against the
repository audit. Star counts and release observations are snapshots, not claims of
quality or long-term growth. Inferences are labeled as such.

## Executive finding

Workrig should position itself as a trustworthy coding-agent harness: fast first
success, isolated worktrees, deterministic policy enforcement, measurable
verification, and recoverable runs. The best adoption patterns from large projects
are clear onboarding, reusable recipes/templates, a visible release rhythm, and a
specific job-to-be-done. The project should not compete on the number of agents,
integrations, or autonomous conversation turns.

## Landscape

| Project | Snapshot signal | Architecture/onboarding lesson | Decision for workrig |
|---|---:|---|---|
| [LangChain](https://github.com/langchain-ai/langchain) | 150.9K stars, 25.3K forks, 17K+ commits | Layered entry points: minimal install, lower-level graph runtime, higher-level agents, and operations tooling | Provide a minimal CLI path, then expose policy/workflow extensions without making the core depend on them |
| [AutoGPT](https://github.com/Significant-Gravitas/AutoGPT) | 189K stars, 45.8K forks | Concrete product jobs, demo-led onboarding, hosted/self-hosted funnel, workflows and marketplace | Lead with three impressive coding recipes and a short proof of safety; defer marketplace behavior |
| [Dify](https://github.com/langgenius/dify) | 163.3K stars, 25.9K forks | Low-code workflow/RAG product, Docker setup, publishing, logs/tracing, community surfaces | Add copy-paste examples and inspectable run reports before considering visual workflow UX |
| [n8n](https://github.com/n8n-io/n8n) | 214.5K stars, 61.9K forks | Visual workflows plus code escape hatches, integrations, and templates | Keep workflows declarative and text-based first; templates are higher ROI than broad connectors |
| [Microsoft AutoGen](https://github.com/microsoft/autogen) | 62K stars; archived in the observed snapshot | Layered core/event runtime and higher-level chat APIs demonstrate capability, but the archive shows maintenance risk | Treat architecture as reference only; avoid coupling to a framework that is no longer maintained |
| [LangGraph](https://github.com/langchain-ai/langgraph) | 46.4K stars | Durable, graph-oriented agent execution and observability | Borrow explicit state transitions and checkpoint vocabulary, not the dependency footprint |

Observed adoption drivers (inference from the linked repositories): a clear job,
one-command or one-minute first success, examples/templates that solve real tasks,
an opinionated default with extension points, production visibility, and consistent
community/release practices. Stars measure attention, not correctness.

## Skills and MCP supply-chain review

No external skill or server is adopted in this phase. Existing local skills overlap
with planning, testing, debugging, review, security, and MCP authoring; any future
addition must first pass the registry and duplicate check requested in Phase 3.

| Candidate | License/activity evidence | Security review | Decision |
|---|---|---|---|
| [vercel-labs/skills](https://github.com/vercel-labs/skills) | MIT, active, 44K+ stars | Fetches GitHub/URLs, may use `GITHUB_TOKEN`, can launch agents; offers audit/pinning/lockfile controls | Study as a distribution model; do not add until local skill provenance and pinning exist |
| [itsthecsguy/ratchet](https://github.com/itsthecsguy/ratchet) | MIT, active, 586 stars | Executes configured setup through `sh -c`; must remain inside a sandbox with scrubbed env | Evaluate as a CI/policy reference, not an unreviewed runtime dependency |
| [github/github-mcp-server](https://github.com/github/github-mcp-server) | MIT, active, 35K+ stars, vendor-owned | GitHub API network and PAT boundary; supports toolsets/scope filtering and mutating operations | Future optional adapter, read-only and least-privilege by default |
| [PrefectHQ/fastmcp](https://github.com/PrefectHQ/fastmcp) | Apache-2.0, active, 29K+ stars | Supports stdio/HTTP/auth/host controls, but has meaningful command-injection/SSRF/confused-deputy history | Evaluate only with current pinned release, auth, and security regression tests |
| [modelcontextprotocol/inspector](https://github.com/modelcontextprotocol/inspector) | Active, 4K+ stars | Can spawn local MCP processes and handle OAuth/env secrets | Test-only diagnostic tool in an isolated environment |
| [obra/superpowers](https://github.com/obra/superpowers) | MIT, active, 339K+ stars | High-value workflows, but includes scripts/hooks/subagents and update behavior | Use as reviewed workflow inspiration; pin and audit before copying anything |

Rejected for direct adoption:

- [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers):
  reference implementations explicitly not production-ready; the Git server's
  trusted-repository execution model is too broad for a default dependency.
- [anthropics/skills](https://github.com/anthropics/skills): no repository-level
  license observed and described as educational/demo material.
- [awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers) and
  [awesome-llm-apps](https://github.com/Shubhamsaboo/awesome-llm-apps): catalogs,
  not security-reviewed executable components.
- [last30days-skill](https://github.com/mvanhorn/last30days-skill): broad web access
  and reported audit/index concerns; use only as an example for source review.
- [apify/apify-mcp-server](https://github.com/apify/apify-mcp-server): broad remote
  scraping and provider credentials are outside the deterministic core.

The supply-chain rule is simple: no install by popularity alone; record source,
license, pinned revision, network behavior, shell execution, secret access, and
tests in `SKILLS_REGISTRY.md`.

## Orchestration decision matrix

Relative scores are 1 (low) to 5 (high). Cost and latency are overhead; reliability
means bounded repository correctness, not merely task completion.

| Pattern | Cost | Latency | Complexity | Reliability | Observability | Fit now |
|---|---:|---:|---:|---:|---:|---:|
| Planner–executor | 2 | 2 | 2 | 4 | 4 | 5 |
| Orchestrator–worker | 3–5 | 3 | 3–4 | 4 | 3 | 4 for explicit parallel mode |
| Debate/critic | 3–5 | 4 | 3 | 4–5 | 4 | 4 as one bounded review |
| Hierarchical | 4–5 | 4–5 | 5 | 3–4 | 2–3 | 2 |
| Swarm/peer handoff | 3–5 | 3–5 | 4 | 2–3 | 2 | 1–2 |
| Event-driven durable | 2–4/task plus platform cost | 3–5 | 5 | 5 for crash recovery | 5 | 2 now, 5 later |

References: [Anthropic, Building effective agents](https://www.anthropic.com/research/building-effective-agents),
[HyperAgent](https://arxiv.org/abs/2409.16299), [AutoGen group chat patterns](https://microsoft.github.io/autogen/stable/user-guide/core-user-guide/design-patterns/group-chat.html),
[AutoGen Swarm](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/swarm.html),
[Temporal durable execution](https://docs.temporal.io/durable-execution), and
[SWE-Debate](https://arxiv.org/abs/2507.23348).

## Recommendation

Use planner–executor as the default: deterministic router/context retrieval, one
structured plan, one implementation worker in an isolated worktree, deterministic
policy and verification, then an optional one-shot diff critic. Keep
orchestrator–worker fan-out only for explicit independent subtasks with fixed file
ownership. Add an append-only local event log before adopting a broker or remote
workflow system. Avoid swarm and recursive hierarchy until the product becomes a
distributed service.

This is intentionally conservative: [equal-inference-cost research](https://arxiv.org/abs/2609.04217)
warns that multi-agent structures can lose their apparent gains when extra model
calls are not budgeted fairly.

## Team implications

The smallest team that covers the product is:

- **Harness/platform engineer:** owns subprocess adapters, worktrees, queue/state,
  checkpoints, policy, sandboxing, and cost/latency telemetry.
- **AI researcher/evals engineer:** owns routing experiments, prompt/skill changes,
  fixture tasks, failure taxonomy, and regression evaluation. This role proposes
  improvements; it never auto-modifies core code without review.
- **Implementation specialist:** executes the scoped change and reports structured
  artifacts.
- **Reviewer/security engineer:** runs deterministic gates and one bounded critic
  pass for high-risk work.
- **Docs/community engineer:** turns verified behavior into recipes, examples,
  release notes, and contributor guidance.

These are responsibilities, not five mandatory model calls. A normal task uses the
harness, implementation, and deterministic reviewer; the AI researcher and docs
roles operate in the offline eval/release loop. The existing domain registry can
map to these responsibilities without adding more agents by default.

