# Sutra AI — 15-Category Technical Stack Proposal

**Authors:** Anvesh (Research) · Satya (Evidence Auditor) · Arjun (Forge Architecture) · Vikram (CEO)
**Target Workspace:** `/Users/nitrousoxide/ai-company-hq`
**Date:** 2026-12-16
**Status:** Proposal Only — **No Installs Executed** (per `.team/constitution.md` §9)

---

## Executive Summary (Vikram & Arjun)

Sutra AI's operating model requires a **minimal, deterministic-first, local-capable, auditable stack** that supports:
- **CoALA 3-Layer Repo-Scoped Memory** (`.agents/memory/<agent>.md`, max 200 lines)
- **Shishya Local LLM Intern Pool** (`ollama` / `llama.cpp` / `vLLM` / `LM Studio`) for Tier 0 offload
- **Tiered Cost Routing (Tiers 0–3)** with strict context efficiency and progressive skill disclosure (`SKILL.md`)
- **Independent Assurance (`Tarka`, `Maanak`, `Rakshak`)** with reproducible evals and security boundaries

**Core Architectural Principle:** Do not adopt 15 separate frameworks. Adopt the **smallest composable stack** where existing local CLIs (`synap`, `ollama`, `uv`, `ruff`, `gh`) and file-native Markdown/Git primitives cover multiple categories simultaneously, and only add external open-source components when a concrete gap cannot be solved deterministically.

---

## Evaluation Methodology & Evidence Standard (Satya)

Every candidate across all **15 categories** is evaluated on all **13 criteria**:
1. **Actual capabilities** — verified functional scope
2. **Architecture** — runtime model, language, state/storage design
3. **Maturity & recent maintenance** — ecosystem standing; exact star counts and commit dates marked `unknown` when not directly observed in live tool output
4. **Documentation** — clarity of official docs/specs
5. **License** — verified OSS/source-available license
6. **Security** — isolation, secret handling, untrusted-input posture
7. **Performance** — latency, memory/CPU footprint, native speed
8. **Extensibility** — plugin/SDK/CLI composability
9. **Context efficiency** — token overhead and progressive disclosure support
10. **Tool interoperability** — MCP, OpenAI-compatible APIs, CLI/JSON pipes
11. **Local model support** — Ollama / llama.cpp / vLLM / OpenAI-compatible endpoint support
12. **Integration cost** — glue code and migration effort
13. **Operational complexity** — daemons, DBs, containers, and maintenance burden

**Zero-Fabrication Rule:** Any exact metric (star counts, release dates, benchmark scores) not directly observed in primary-source tool output during this session is explicitly marked `unknown`.

---

## Category 1: AI Agent Harnesses & Coding Agents

### 13-Criteria Scorecard
| Criterion | Aider (`Aider-AI/aider`) | OpenHands (`OpenHands/OpenHands`) | Goose (`aaif-goose/goose`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Terminal pair-programmer, Git-native diffs, repo map | Full autonomous software engineer in sandboxed container | Extensible local/CLI & desktop agent with MCP toolkits |
| 2. Architecture | Python CLI + Tree-sitter repo map + Git commits | Python/React event-stream runtime + Docker/sandbox | Rust/TypeScript runtime (`oi-kit`) + MCP extensions |
| 3. Maturity & maintenance | High adoption; exact stars/last commit: `unknown` | Active OSS project; exact stars/last commit: `unknown` | Linux Foundation AAIF hosted (orig. Block); exact stars/dates: `unknown` |
| 4. Documentation | Strong CLI & model docs | Comprehensive architecture & sandbox docs | Clear extension & MCP docs |
| 5. License | Apache-2.0 | MIT (Enterprise variants have separate trial/commercial terms) | Apache-2.0 |
| 6. Security | Local execution; relies on user approval/Git | Strong container/sandbox isolation by design | Local execution; relies on extension permissions |
| 7. Performance | Fast CLI loop; low overhead | Heavy (container startup + event stream) | Fast native Rust core |
| 8. Extensibility | Model/linter config, limited plugin model | Event-stream actions & microagents | First-class MCP extension architecture |
| 9. Context efficiency | High (Tree-sitter repo map + targeted file edits) | Moderate-Low (full trajectory/observation logs) | Moderate (depends on loaded MCP tool schemas) |
| 10. Tool interoperability | Git, linters, test runners; limited MCP | Browser, bash, editor, MCP | Native MCP client |
| 11. Local model support | Strong (Ollama, llama.cpp, OpenAI-compatible) | Supported via LiteLLM/OpenAI-compatible | Supported via provider adapters |
| 12. Integration cost | Very low (CLI subprocess) | High (Docker/runtime orchestration) | Low-Moderate |
| 13. Operational complexity | Very low (single CLI) | High (containers, runtime server) | Low |

### Candidate Profiles
- **Aider** (`https://github.com/Aider-AI/aider`)
  - **Problem solved:** Reliable, Git-tracked LLM code editing from the terminal without IDE lock-in.
  - **Key capabilities:** Automatic Git commits per edit, Tree-sitter repository mapping, lint/test auto-fixing, multi-provider & local LLM support.
  - **Known limitations:** Single-agent terminal loop; not a multi-agent orchestrator or sandboxed browser/OS agent.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active GitHub repository `Aider-AI/aider`; exact star count and latest commit date: `unknown`.
  - **Why worth considering:** Minimal operational overhead and Git-native auditability.
  - **Comparison:** Much lighter than OpenHands; narrower in autonomous OS/browser scope than Goose or OpenHands, but superior in Git-diff discipline.

- **OpenHands** (`https://github.com/OpenHands/OpenHands`)
  - **Problem solved:** End-to-end autonomous coding, browsing, and shell execution inside isolated sandboxes.
  - **Key capabilities:** Event-stream agent architecture, Docker/cloud sandboxes, web UI + headless CLI, multi-agent delegation.
  - **Known limitations:** Heavyweight operational footprint (Docker runtime); enterprise cloud features use separate commercial/trial terms.
  - **License:** MIT License (core OSS repo).
  - **Maintenance evidence:** Active GitHub repository `OpenHands/OpenHands`; exact star count and latest commit date: `unknown`.
  - **Why worth considering:** Best when untrusted code execution requires full container isolation.
  - **Comparison:** Far heavier than Aider or Goose; justified only for isolated autonomous execution workloads.

- **Goose** (`https://github.com/aaif-goose/goose`)
  - **Problem solved:** Vendor-neutral, MCP-native developer agent harness.
  - **Key capabilities:** Native MCP extension host, CLI and desktop interfaces, recipe/workflow support.
  - **Known limitations:** Younger ecosystem under AAIF governance; extension quality varies.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Hosted under Agentic AI Foundation (Linux Foundation) at `aaif-goose/goose`; exact star count and latest commit date: `unknown`.
  - **Why worth considering:** Clean MCP-first design with Apache-2.0 governance.
  - **Comparison:** More extensible via MCP than Aider; lighter than OpenHands.

---

## Category 2: Multi-Agent Orchestration

### 13-Criteria Scorecard
| Criterion | LangGraph (`langchain-ai/langgraph`) | CrewAI (`crewAIInc/crewAI`) | AutoGen (`microsoft/autogen`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Stateful cyclic graphs, checkpoints, human-in-the-loop | Role-based Crews + deterministic Flows | Event-driven/conversational multi-agent runtime |
| 2. Architecture | Python/JS state-machine graph + checkpointers | Python role/task abstraction + Flows | Python/.NET actor/message-passing runtime |
| 3. Maturity & maintenance | Widely adopted; exact stars/dates: `unknown` | Widely adopted; exact stars/dates: `unknown` | Mature, undergoing ecosystem split (AG2/MS Agent Framework); exact stars/dates: `unknown` |
| 4. Documentation | Extensive graph & persistence docs | Accessible quickstarts; enterprise-tilted | Good core docs; migration complexity |
| 5. License | MIT (core library; Platform has commercial tiers) | MIT (core; AMP/Enterprise commercial) | MIT (`LICENSE-CODE`) |
| 6. Security | Relies on host/tool sandboxing | Relies on host/tool sandboxing | Relies on Docker/executor config |
| 7. Performance | Low Python graph overhead | Moderate Python overhead | Moderate async runtime overhead |
| 8. Extensibility | High (custom nodes, edges, reducers) | Moderate (role/tool abstractions) | High (custom agents/topics) |
| 9. Context efficiency | High if state reducers are disciplined | Moderate (role prompts can bloat) | Low-Moderate (chat history accumulation) |
| 10. Tool interoperability | LangChain ecosystem + MCP adapters | CrewAI tools + LangChain/MCP | Custom tools + MCP |
| 11. Local model support | Yes (via Ollama/OpenAI-compatible) | Yes (via LiteLLM/Ollama) | Yes (via OpenAI-compatible/Ollama) |
| 12. Integration cost | Moderate (graph schema design) | Low for prototypes; higher for strict control | Moderate-High |
| 13. Operational complexity | Low in-process; High if deploying LangGraph Platform | Low in-process | Moderate |

### Candidate Profiles
- **LangGraph** (`https://github.com/langchain-ai/langgraph`)
  - **Problem solved:** Deterministic state-machine control over cyclic, long-running multi-agent workflows with checkpointing.
  - **Key capabilities:** Explicit state schemas, conditional edges, durable checkpoints, interrupt/human-in-the-loop.
  - **Known limitations:** Encourages LangChain ecosystem coupling unless kept strictly to `langgraph` core; managed Platform is commercial.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `langchain-ai/langgraph`; exact star count/dates: `unknown`.
  - **Why worth considering:** Best programmatic state-machine semantics when code-level orchestration is needed.
  - **Comparison:** More deterministic and debuggable than CrewAI's role-play or AutoGen's group-chat loops.

- **CrewAI** (`https://github.com/crewAIInc/crewAI`)
  - **Problem solved:** Rapid role-based multi-agent task delegation.
  - **Key capabilities:** Crews (autonomous role teams) and Flows (event-driven orchestration), built-in memory/tool hooks.
  - **Known limitations:** Opinionated abstractions can fight strict deterministic routing; commercial AMP control plane.
  - **License:** MIT License (core).
  - **Maintenance evidence:** Active repo `crewAIInc/crewAI`; exact star count/dates: `unknown`.
  - **Why worth considering:** Fast prototyping for role-based pipelines.
  - **Comparison:** Easier onboarding than LangGraph, less granular state control.

- **AutoGen** (`https://github.com/microsoft/autogen`)
  - **Problem solved:** Asynchronous multi-agent conversation and actor-based workflows.
  - **Key capabilities:** Multi-agent chat patterns, code execution, distributed/actor runtime in newer versions.
  - **Known limitations:** Ecosystem fragmentation (community AG2 fork vs. Microsoft Agent Framework direction).
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `microsoft/autogen`; exact star count/dates: `unknown`.
  - **Why worth considering:** Strong research lineage in conversational multi-agent patterns.
  - **Comparison:** Higher governance/roadmap uncertainty than LangGraph.

---

## Category 3: Context Engineering

### 13-Criteria Scorecard
| Criterion | Repomix (`yamadashy/repomix`) | code2prompt (`mufeedvh/code2prompt`) | Cased Kit (`cased/kit`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Repo-to-XML/MD/JSON packer + Secretlint + Tree-sitter compress | Rust CLI repo-to-prompt with Handlebars templates & MCP | Python toolkit for repo mapping, symbol extraction, search |
| 2. Architecture | Node.js/TypeScript CLI + Tree-sitter + Secretlint | Rust binary + Tree-sitter + tiktoken | Python library/CLI + Tree-sitter |
| 3. Maturity & maintenance | Widely used; exact stars/dates: `unknown` | Active Rust CLI; exact stars/dates: `unknown` | Newer AI devtool; exact stars/dates: `unknown` |
| 4. Documentation | Clear CLI & config docs | Clear CLI & template docs | Good Python API docs |
| 5. License | MIT | MIT | MIT |
| 6. Security | Built-in Secretlint secret redaction | `.gitignore` filtering; no built-in secret scanner noted | Read-only local analysis |
| 7. Performance | Fast (Node.js) | Very fast (native Rust) | Moderate (Python) |
| 8. Extensibility | Custom ignore, output formats, MCP mode | Handlebars templates, filters, MCP/SDK | Python API for custom pipelines |
| 9. Context efficiency | High (`--compress` strips bodies via Tree-sitter) | Moderate-High (filtering + token count) | High (symbol-level extraction) |
| 10. Tool interoperability | CLI, MCP server | CLI, MCP, Python/Rust SDK | Python library, CLI |
| 11. Local model support | Model-agnostic text/XML output | Model-agnostic + tokenizers | Model-agnostic |
| 12. Integration cost | Very low | Very low | Low |
| 13. Operational complexity | Very low (stateless CLI) | Very low (stateless CLI) | Low |

### Candidate Profiles
- **Repomix** (`https://github.com/yamadashy/repomix`)
  - **Problem solved:** Turning a codebase into a clean, secret-checked, token-counted context bundle.
  - **Key capabilities:** XML/Markdown/JSON output, `.gitignore` awareness, Secretlint integration, Tree-sitter `--compress` mode.
  - **Known limitations:** Whole-repo packing does not replace targeted symbol-graph queries on very large monorepos.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `yamadashy/repomix`; exact star count/dates: `unknown`.
  - **Why worth considering:** Built-in Secretlint check prevents accidental secret leakage into prompts.
  - **Comparison:** Safer default than `code2prompt` due to Secretlint; slower than Rust `code2prompt` on huge trees.

- **code2prompt** (`https://github.com/mufeedvh/code2prompt`)
  - **Problem solved:** High-speed codebase-to-prompt generation with custom templating.
  - **Key capabilities:** Rust performance, directory tree rendering, Handlebars templates, token counting, MCP support.
  - **Known limitations:** Less focused on built-in secret redaction than Repomix.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `mufeedvh/code2prompt`; exact star count/dates: `unknown`.
  - **Why worth considering:** Fastest stateless packer for scripted pipelines.
  - **Comparison:** Faster than Repomix; less security-batteries-included.

- **Cased Kit** (`https://github.com/cased/kit`)
  - **Problem solved:** Programmatic codebase mapping and symbol-level context assembly in Python.
  - **Key capabilities:** Symbol extraction, dependency analysis (Python/JS/Rust/Go), multi-repo search.
  - **Known limitations:** Narrower language coverage than generic text packers.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `cased/kit`; exact star count/dates: `unknown`.
  - **Why worth considering:** Useful if building Python-native context pipelines.
  - **Comparison:** More programmatic than Repomix/code2prompt, but overlaps with `synap` (already installed locally).

---

## Category 4: Long-Term & Short-Term Memory

### 13-Criteria Scorecard
| Criterion | Mem0 (`mem0ai/mem0`) | Letta (`letta-ai/letta`) | Graphiti / Zep (`getzep/graphiti`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Drop-in user/agent/session memory extraction & retrieval | Stateful agent runtime with explicit core/archival/recall memory | Temporal knowledge graph memory for dynamic facts |
| 2. Architecture | Python/TS SDK + vector/graph stores | Server/runtime + SQL/vector backend | Python + Neo4j/graph DB + LLM entity extraction |
| 3. Maturity & maintenance | High adoption; exact stars/dates: `unknown` | Mature (evolved from MemGPT); exact stars/dates: `unknown` | Active temporal graph engine (Zep CE deprecated); exact stars/dates: `unknown` |
| 4. Documentation | Good SDK & self-host docs | Detailed memory-tier & server docs | Good Graphiti graph docs |
| 5. License | Apache-2.0 (OSS SDK; Cloud is commercial) | Apache-2.0 | Apache-2.0 (Graphiti) |
| 6. Security | Depends on backing vector/graph DB | Server auth/state isolation | Depends on graph DB & LLM calls |
| 7. Performance | LLM extraction adds latency per write | In-context paging + DB queries | Graph ingestion LLM-heavy; fast queries |
| 8. Extensibility | Pluggable vector/LLM backends | Custom tools, memory blocks, `letta-code` | Custom entity schemas |
| 9. Context efficiency | High (retrieves top-k memories) | High (OS-style memory paging) | High (temporal subgraph retrieval) |
| 10. Tool interoperability | Python/TS SDKs, MCP | REST/SDK, MCP | Python SDK, MCP |
| 11. Local model support | Yes (Ollama/local embeddings) | Yes (Ollama/vLLM/llama.cpp) | Yes (OpenAI-compatible local LLMs) |
| 12. Integration cost | Moderate (requires vector store) | High (adopts Letta server as runtime) | High (requires Neo4j/graph infra) |
| 13. Operational complexity | Moderate (vector DB + LLM extractor) | High (persistent app server) | High (graph DB + extraction pipeline) |

### Candidate Profiles
- **Mem0** (`https://github.com/mem0ai/mem0`)
  - **Problem solved:** Persistent cross-session memory extraction and semantic recall without building custom pipelines.
  - **Key capabilities:** Multi-level memory (user/session/agent), automatic fact extraction/deduplication, optional graph memory.
  - **Known limitations:** Relies on LLM calls during memory write/consolidation; adds vector DB dependency.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `mem0ai/mem0`; exact star count/dates: `unknown`.
  - **Why worth considering:** Cleanest drop-in SDK if Sutra AI ever outgrows file-based CoALA memory.
  - **Comparison:** Lighter integration than Letta (which wants to own the agent loop) or Graphiti (which requires Neo4j).

- **Letta** (`https://github.com/letta-ai/letta`)
  - **Problem solved:** OS-style virtual context management (core, recall, archival memory) for long-lived stateful agents.
  - **Key capabilities:** Self-editing memory blocks, persistent agent server, `letta-code` terminal UI.
  - **Known limitations:** Heavyweight server architecture; hard to use purely as a passive library.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `letta-ai/letta`; exact star count/dates: `unknown`.
  - **Why worth considering:** Strongest conceptual model for agent-managed memory tiers.
  - **Comparison:** Much higher lock-in than Mem0 or Sutra's native `.agents/memory/<agent>.md` + `synap` CoALA memory.

- **Graphiti (Zep)** (`https://github.com/getzep/graphiti`)
  - **Problem solved:** Temporally aware knowledge graphs that track how facts change over time (`valid_from` / `invalid_at`).
  - **Key capabilities:** Bi-temporal fact tracking, incremental graph updates without full recomputation.
  - **Known limitations:** Legacy monolithic Zep CE was sunset; Graphiti requires graph DB infrastructure (e.g., Neo4j).
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `getzep/graphiti`; exact star count/dates: `unknown`.
  - **Why worth considering:** Aligns conceptually with CoALA `valid_from`/`supersedes` semantics.
  - **Comparison:** Overkill operationally for repo-scoped `.agents/memory/*.md` files, but strong for future multi-tenant product memory.

---

## Category 5: Git-Aware Context Engines

### 13-Criteria Scorecard
| Criterion | `synap` (Local CLI Skill) | `ast-grep` (`ast-grep/ast-grep`) | `tree-sitter` (`tree-sitter/tree-sitter`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Git-aware AST symbol graph, blast radius, PageRank hubs, token-budgeted `pack`/`ctx`, CoALA memory | Structural AST search, lint, rewrite, `outline` | Incremental concrete syntax tree parser library |
| 2. Architecture | Local binary CLI + Git/AST graph + local memory | Rust CLI over Tree-sitter grammars | C/Rust incremental parser + language bindings |
| 3. Maturity & maintenance | Installed locally (`/Users/nitrousoxide/.local/bin/synap`); public repo/stars: `unknown` | Widely adopted; exact stars/dates: `unknown` | Industry standard (used by GitHub); exact stars/dates: `unknown` |
| 4. Documentation | Local `SKILL.md` verified; external docs: `unknown` | Strong CLI & pattern docs | Comprehensive grammar & API docs |
| 5. License | `unknown` (local binary; unverified upstream license) | MIT | MIT |
| 6. Security | Deterministic local execution; no cloud calls | Deterministic local execution | Deterministic local library |
| 7. Performance | Fast local CLI | Very fast (Rust) | Extremely fast (C/incremental) |
| 8. Extensibility | CLI subcommands (`sync`, `pack`, `blast`, `recall`) | YAML rules, custom languages, CI action | Custom grammars & bindings |
| 9. Context efficiency | Very high (`skeleton`, `outline`, `pack`, `ctx`) | High (`outline` & targeted AST matches) | Foundation for AST-level stripping |
| 10. Tool interoperability | CLI/shell-first; zero-install in this env | CLI, JSON output, GitHub Actions | Embedded in editors/CLIs |
| 11. Local model support | Model-agnostic (feeds any LLM) | Model-agnostic | Model-agnostic |
| 12. Integration cost | Zero (already installed) | Low | High if used raw (library, not CLI workflow) |
| 13. Operational complexity | Very low (single CLI) | Very low (single binary) | Low as dependency; high to build on directly |

### Candidate Profiles
- **`synap`** (Local CLI: `/Users/nitrousoxide/.local/bin/synap`; external repo: `unknown`)
  - **Problem solved:** Deterministic Git-aware symbol graphs, blast radius of uncommitted changes, token-budgeted context packing, and CoALA memory.
  - **Key capabilities:** `search`, `explain`, `skeleton`, `outline`, `blast`, `hubs`, `pack`, `ctx`, `remember`/`recall`, `sync`.
  - **Known limitations:** Upstream repo/license not verified in this session (`unknown`); already installed locally.
  - **License:** `unknown`.
  - **Maintenance evidence:** Local binary present and documented in `~/.gemini/config/skills/synap/SKILL.md`; external dates/stars: `unknown`.
  - **Why worth considering:** Purpose-built for Sutra AI's exact workflow with zero new installs.
  - **Comparison:** Combines Git-diff blast radius + AST skeletons + CoALA memory in one CLI, whereas `ast-grep` only does structural search/rewrite/outline.

- **`ast-grep` (`sg`)** (`https://github.com/ast-grep/ast-grep`)
  - **Problem solved:** Exact structural code search, linting, and refactoring without regex fragility.
  - **Key capabilities:** Code-syntax pattern matching, YAML lint rules, `ast-grep outline`, CI action.
  - **Known limitations:** Single-file/pattern AST scope; does not build cross-file Git blast-radius or PageRank symbol graphs.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `ast-grep/ast-grep`; exact star count/dates: `unknown`.
  - **Why worth considering:** Best deterministic structural search/rewrite complement.
  - **Comparison:** Complementary to `synap`; weaker on cross-file Git graph awareness, stronger on deterministic code rewrites.

- **`tree-sitter`** (`https://github.com/tree-sitter/tree-sitter`)
  - **Problem solved:** Fast, error-tolerant incremental parsing across programming languages.
  - **Key capabilities:** Concrete syntax trees, S-expression queries, multi-language grammars.
  - **Known limitations:** Low-level parsing library, not a Git-aware context engine out of the box.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `tree-sitter/tree-sitter`; exact star count/dates: `unknown`.
  - **Why worth considering:** Underlying primitive powering `ast-grep`, `Aider`, and `Repomix`.
  - **Comparison:** Foundation layer rather than an end-user context engine.

---

## Category 6: Repository Indexing & Code Understanding

### 13-Criteria Scorecard
| Criterion | Zoekt (`sourcegraph/zoekt`) | SCIP (`scip-code/scip`) | Cased Kit (`cased/kit`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Fast trigram-based code search & symbol ranking | Precise compiler-grade code intelligence (definitions/refs) | Python symbol extraction & multi-repo search |
| 2. Architecture | Go trigram index + web/RPC server | Protobuf schema + per-language indexers | Python + Tree-sitter |
| 3. Maturity & maintenance | Battle-tested at Sourcegraph; exact stars/dates: `unknown` | Standard successor to LSIF; exact stars/dates: `unknown` | Newer toolkit; exact stars/dates: `unknown` |
| 4. Documentation | Technical/ops-oriented | Clear protocol & indexer docs | Good Python docs |
| 5. License | Apache-2.0 | Apache-2.0 | MIT |
| 6. Security | Self-hosted read-only index | Offline static index files | Local read-only |
| 7. Performance | Sub-second search across massive orgs | Fast query once indexed; indexing is build-time | Moderate (Python) |
| 8. Extensibility | RPC/HTTP search API | Any language via SCIP indexer | Python API |
| 9. Context efficiency | High (exact line/symbol hits) | Very high (exact def/ref spans) | High (symbol extraction) |
| 10. Tool interoperability | HTTP/CLI | CLI, language servers, static analysis | Python/CLI |
| 11. Local model support | Model-agnostic | Model-agnostic | Model-agnostic |
| 12. Integration cost | High (indexing daemon) | Moderate-High (per-language indexers) | Low |
| 13. Operational complexity | High (daemon + disk indexes) | Moderate (CI/build-step indexing) | Low |

### Candidate Profiles
- **Zoekt** (`https://github.com/sourcegraph/zoekt`)
  - **Problem solved:** Sub-second regex and symbol search across thousands of repositories.
  - **Key capabilities:** Trigram indexing, symbol-aware ranking, Git-branch indexing.
  - **Known limitations:** Overkill for single-repo or small-HQ agent workflows; requires running an indexer daemon.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `sourcegraph/zoekt`; exact star count/dates: `unknown`.
  - **Why worth considering:** Gold standard if Sutra AI scales to indexing hundreds of large external repos.
  - **Comparison:** Far heavier than `synap` or `ripgrep` for small/medium repos.

- **SCIP** (`https://github.com/scip-code/scip`)
  - **Problem solved:** Compiler-accurate cross-file/cross-repo "go to definition" and "find references".
  - **Key capabilities:** Language-agnostic protobuf index, official indexers (`scip-go`, `scip-typescript`, etc.).
  - **Known limitations:** Requires language-specific build/indexer passes; not instant on dirty working trees.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `scip-code/scip`; exact star count/dates: `unknown`.
  - **Why worth considering:** Highest precision for static type/reference resolution.
  - **Comparison:** More accurate than Tree-sitter heuristics, but slower and requires per-language indexers.

- **Cased Kit** (`https://github.com/cased/kit`)
  - **Problem solved:** Lightweight Python codebase indexing for AI agents.
  - **Key capabilities:** AST symbol extraction, dependency mapping, multi-repo search.
  - **Known limitations:** Less battle-tested at scale than Zoekt/SCIP.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `cased/kit`; exact star count/dates: `unknown`.
  - **Why worth considering:** Easy Python embedding.
  - **Comparison:** Lighter than Zoekt/SCIP; redundant with `synap` in this workspace.

---

## Category 7: RAG (Retrieval-Augmented Generation)

### 13-Criteria Scorecard
| Criterion | Qdrant (`qdrant/qdrant`) | LanceDB (`lancedb/lancedb`) | LlamaIndex (`run-llama/llama_index`) | Haystack (`deepset-ai/haystack`) |
| :--- | :--- | :--- | :--- | :--- |
| 1. Actual capabilities | High-perf vector DB + hybrid/sparse search | Embedded/serverless multimodal vector DB | Data connectors, chunking, query/agent pipelines | Modular NLP/RAG pipeline framework |
| 2. Architecture | Rust server/embedded + HNSW | Rust/Lance columnar format (in-process) | Python framework | Python DAG pipeline framework |
| 3. Maturity & maintenance | Mature; exact stars/dates: `unknown` | Active; exact stars/dates: `unknown` | Very mature; exact stars/dates: `unknown` | Mature; exact stars/dates: `unknown` |
| 4. Documentation | Excellent | Good | Extensive | Strong |
| 5. License | Apache-2.0 | Apache-2.0 | MIT | Apache-2.0 |
| 6. Security | RBAC/TLS in server mode | Local file-based (no network surface) | Depends on connectors/stores | Depends on components |
| 7. Performance | Very fast (Rust) | Very fast zero-copy (Lance/Arrow) | Python orchestration overhead | Python pipeline overhead |
| 8. Extensibility | REST/gRPC, payload filtering | Python/JS/Rust SDKs | 100s of LlamaHub integrations | Clean custom Component API |
| 9. Context efficiency | High (filtered hybrid retrieval) | High (hybrid + metadata filtering) | Depends on retriever config | Depends on retriever config |
| 10. Tool interoperability | Python/TS/Rust, MCP servers | Python/TS/Rust, DuckDB/Arrow | MCP/LangChain/all major DBs | Qdrant, LanceDB, OpenTelemetry |
| 11. Local model support | Model-agnostic | Built-in/local embedding hooks | Yes (Ollama, HuggingFace) | Yes (Ollama, HF, vLLM) |
| 12. Integration cost | Low-Moderate | Very low (embedded, zero server) | Low-Moderate | Low-Moderate |
| 13. Operational complexity | Moderate (server) / Low (local mode) | Very low (embedded files) | Low-Moderate | Low-Moderate |

### Candidate Profiles
- **LanceDB** (`https://github.com/lancedb/lancedb`)
  - **Problem solved:** Embedded, serverless vector + full-text + multimodal search without running a database daemon.
  - **Key capabilities:** In-process Python/TS/Rust execution, Lance columnar storage, hybrid search, Arrow interoperability.
  - **Known limitations:** Distributed multi-node clustering is less mature than Qdrant server/cloud.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `lancedb/lancedb`; exact star count/dates: `unknown`.
  - **Why worth considering:** Zero-daemon embedded footprint fits Sutra AI's minimal-ops philosophy.
  - **Comparison:** Much lower operational complexity than Qdrant server; faster and more scalable than SQLite-vec for large datasets.

- **Qdrant** (`https://github.com/qdrant/qdrant`)
  - **Problem solved:** Production-grade vector + sparse/hybrid search with rich payload filtering.
  - **Key capabilities:** HNSW indexing, quantization, sparse+dense hybrid search, local Python mode or Rust server.
  - **Known limitations:** Separate server daemon required for multi-client production use.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `qdrant/qdrant`; exact star count/dates: `unknown`.
  - **Why worth considering:** Best dedicated vector DB if a product needs a network-accessible service.
  - **Comparison:** Stronger distributed/server features than LanceDB; higher ops cost than embedded LanceDB.

- **Haystack** (`https://github.com/deepset-ai/haystack`) vs **LlamaIndex** (`https://github.com/run-llama/llama_index`)
  - **Problem solved:** End-to-end ingestion, chunking, retrieval, and reranking pipelines.
  - **Key capabilities:** Explicit typed pipelines (Haystack) vs. massive connector/index ecosystem (LlamaIndex).
  - **Known limitations:** Both add Python framework abstraction layers that are unnecessary if simple `uv`/Python + LanceDB/Qdrant suffices.
  - **License:** Haystack: Apache-2.0; LlamaIndex: MIT.
  - **Maintenance evidence:** Active repos `deepset-ai/haystack` and `run-llama/llama_index`; exact stars/dates: `unknown`.
  - **Why worth considering:** Useful when building complex multi-stage document RAG products.
  - **Comparison:** Haystack's explicit DAGs are cleaner for engineering discipline; LlamaIndex has broader data connectors.

---

## Category 8: MCP & Tool Integration

### 13-Criteria Scorecard
| Criterion | Official MCP SDKs (`modelcontextprotocol`) | FastMCP (`jlowin/fastmcp` / `PrefectHQ/fastmcp`) |
| :--- | :--- | :--- |
| 1. Actual capabilities | Standard protocol spec + official TS/Python/Go/Java SDKs & reference servers | Ergonomic Pythonic framework for building MCP servers & clients |
| 2. Architecture | JSON-RPC 2.0 over stdio / Streamable HTTP | Python decorators + Pydantic schemas on top of MCP spec |
| 3. Maturity & maintenance | Official standard; exact stars/dates: `unknown` | Widely adopted Python MCP builder; exact stars/dates: `unknown` |
| 4. Documentation | Official spec & quickstarts | Very clear Pythonic docs |
| 5. License | MIT (spec) / Apache-2.0 & MIT transition (SDKs & `servers`) | Apache-2.0 |
| 6. Security | Relies on host consent, OAuth/auth spec, and server sandboxing | Includes auth/middleware patterns; still requires host sandboxing |
| 7. Performance | Low JSON-RPC overhead | Fast async Python |
| 8. Extensibility | Protocol-level (tools, resources, prompts) | High (mounting, proxies, OpenAPI->MCP) |
| 9. Context efficiency | Risk of tool-schema bloat if too many servers loaded | Same protocol-level trade-off |
| 10. Tool interoperability | Universal standard across Claude, Cursor, Goose, etc. | 100% MCP-compliant |
| 11. Local model support | Transport-agnostic (works with local harnesses) | Transport-agnostic |
| 12. Integration cost | Low | Very low for Python tools |
| 13. Operational complexity | Low (stdio subprocesses) to Moderate (HTTP servers) | Low |

### Candidate Profiles
- **Official MCP SDKs & Reference Servers** (`https://github.com/modelcontextprotocol`)
  - **Problem solved:** Standardized, vendor-neutral tool/resource/prompt integration between models and external systems.
  - **Key capabilities:** Typed JSON-RPC transport (stdio & HTTP), official SDKs, reference servers (`modelcontextprotocol/servers`).
  - **Known limitations:** Loading dozens of MCP tool definitions eagerly bloats context windows; security depends on strict host permissioning.
  - **License:** MIT (spec) / Apache-2.0 & MIT (SDKs & reference servers).
  - **Maintenance evidence:** Active org `modelcontextprotocol`; exact star counts/dates: `unknown`.
  - **Why worth considering:** De facto industry standard for interoperable agent tools.
  - **Comparison:** Prefer local CLIs first (zero schema bloat); use MCP only when stateful/cross-harness tool interoperability is required.

- **FastMCP** (`https://github.com/jlowin/fastmcp`)
  - **Problem solved:** Eliminates boilerplate when writing custom Python MCP servers.
  - **Key capabilities:** Decorator-based tools/resources, OpenAPI-to-MCP wrapping, client testing utilities.
  - **Known limitations:** Python-only.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `jlowin/fastmcp` (PrefectHQ); exact star count/dates: `unknown`.
  - **Why worth considering:** Fastest path to wrap an internal Python API as an MCP server.
  - **Comparison:** Higher developer ergonomics than raw official Python SDK.

---

## Category 9: Agent Permissions & Sandboxing

### 13-Criteria Scorecard
| Criterion | E2B (`e2b-dev/e2b`) | Firecracker (`firecracker-microvm/firecracker`) | Bubblewrap (`containers/bubblewrap`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Cloud/self-hosted microVM code-interpreter sandboxes | Low-level KVM microVM hypervisor for serverless isolation | Unprivileged Linux namespace/mount sandboxing CLI |
| 2. Architecture | Firecracker-backed control plane + Python/JS SDKs | Rust VMM over Linux KVM | C binary using Linux user namespaces |
| 3. Maturity & maintenance | Active OSS + cloud; exact stars/dates: `unknown` | Battle-tested (AWS Lambda); exact stars/dates: `unknown` | Mature Linux utility; exact stars/dates: `unknown` |
| 4. Documentation | Good SDK & self-host docs | Deep technical hypervisor docs | Manpages & Linux distro docs |
| 5. License | Apache-2.0 | Apache-2.0 | LGPL-2.0-or-later |
| 6. Security | Strong VM-level hardware isolation | Strongest VM-level isolation | Process/FS namespace isolation (shares host kernel) |
| 7. Performance | Sub-second sandbox boot | ~125ms microVM boot | Near-zero overhead (process-level) |
| 8. Extensibility | Custom templates, filesystem/process APIs | Low-level VMM API | CLI flags for mounts/network/namespaces |
| 9. Context efficiency | N/A (execution layer) | N/A | N/A |
| 10. Tool interoperability | Python/JS SDKs, MCP adapters | Orchestrated via containerd/custom | CLI wrapper for any command |
| 11. Local model support | Model-agnostic | Model-agnostic | Model-agnostic |
| 12. Integration cost | Low via SDK; High to self-host | Very high (raw hypervisor) | Low on Linux; N/A on macOS |
| 13. Operational complexity | Low (cloud) / High (self-host) | Very high | Low (Linux only) |

### Candidate Profiles
- **E2B** (`https://github.com/e2b-dev/e2b`)
  - **Problem solved:** Safe execution of untrusted LLM-generated code without exposing the host machine.
  - **Key capabilities:** Ephemeral microVMs, file upload/download, persistent code-interpreter sessions, Python/JS SDKs.
  - **Known limitations:** Self-hosting requires Linux KVM infrastructure; cloud usage incurs cost.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `e2b-dev/e2b`; exact star count/dates: `unknown`.
  - **Why worth considering:** Cleanest developer API for untrusted code execution in deployed products.
  - **Comparison:** Far easier than raw Firecracker; stronger isolation than Docker or Bubblewrap.

- **Bubblewrap** (`https://github.com/containers/bubblewrap`)
  - **Problem solved:** Lightweight unprivileged filesystem/network sandboxing for local Linux CLI tools.
  - **Key capabilities:** Mount isolation, read-only binds, network namespace disabling.
  - **Known limitations:** **Linux-only** (not native on macOS HQ); shares host kernel.
  - **License:** LGPL-2.0-or-later.
  - **Maintenance evidence:** Active repo `containers/bubblewrap`; exact star count/dates: `unknown`.
  - **Why worth considering:** Ideal lightweight sandbox for Linux CI/worker nodes.
  - **Comparison:** Zero VM overhead vs. Firecracker/E2B, but weaker kernel boundary and Linux-only.

- **Firecracker** (`https://github.com/firecracker-microvm/firecracker`)
  - **Problem solved:** Multi-tenant hardware-virtualized microVMs at serverless density.
  - **Key capabilities:** Minimal device model, fast boot, strict memory/CPU isolation.
  - **Known limitations:** Too low-level to integrate directly without a control plane (like E2B).
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `firecracker-microvm/firecracker`; exact star count/dates: `unknown`.
  - **Why worth considering:** Underlying gold standard for multi-tenant agent execution.
  - **Comparison:** Use via E2B rather than building raw Firecracker orchestration.

---

## Category 10: Agent Evaluation & Benchmarking

### 13-Criteria Scorecard
| Criterion | Promptfoo (`promptfoo/promptfoo`) | Inspect AI (`UKGovernmentBEIS/inspect_ai`) | DeepEval (`confident-ai/deepeval`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Declarative evals, CI regression matrices, LLM red-teaming | Rigorous sandboxed agent/model evaluations & tool-use benchmarks | Pytest-style unit testing for LLM/RAG/agent metrics |
| 2. Architecture | Node.js/TS CLI + YAML configs | Python framework + sandboxed solver/scorer loops | Python pytest plugin + metric evaluators |
| 3. Maturity & maintenance | Widely adopted; exact stars/dates: `unknown` | UK AISI public-interest framework; exact stars/dates: `unknown` | Active OSS; exact stars/dates: `unknown` |
| 4. Documentation | Excellent YAML & red-team docs | Thorough research/eval docs | Good pytest-style docs |
| 5. License | MIT | MIT | Apache-2.0 |
| 6. Security | Strong red-teaming/jailbreak/prompt-injection probes | Sandboxed tool execution for dangerous/agentic evals | Standard local test runner |
| 7. Performance | Fast concurrent Node.js runner | Async Python + sandbox overhead | Moderate (LLM-as-judge calls) |
| 8. Extensibility | Custom JS/Python assertions & providers | Custom solvers, scorers, tasks, sandboxes | Custom metrics |
| 9. Context efficiency | Good (matrix caching) | Good (structured eval logs) | Moderate |
| 10. Tool interoperability | CLI, CI/CD, Agent Skills bundles | Python, Docker/K8s sandboxes, MCP | Pytest, CI/CD |
| 11. Local model support | Yes (Ollama, llama.cpp, vLLM) | Yes (Ollama, vLLM, HF) | Yes (Ollama, local models) |
| 12. Integration cost | Very low (YAML + CLI) | Moderate (Python eval definitions) | Low (pytest) |
| 13. Operational complexity | Very low | Low-Moderate | Low |

### Candidate Profiles
- **Promptfoo** (`https://github.com/promptfoo/promptfoo`)
  - **Problem solved:** Fast, CI-friendly prompt/agent regression testing and adversarial red-teaming.
  - **Key capabilities:** Declarative `promptfooconfig.yaml`, deterministic + LLM-judge assertions, security red-teaming, local model support.
  - **Known limitations:** Less suited for complex multi-turn OS-sandboxed agent trajectories than Inspect AI.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `promptfoo/promptfoo`; exact star count/dates: `unknown`.
  - **Why worth considering:** Directly empowers both `Maanak` (evals) and `Rudra`/`Kavach` (red-teaming) in one MIT CLI.
  - **Comparison:** Lighter and more security-probe-rich than DeepEval; simpler than Inspect AI for prompt/skill regression.

- **Inspect AI** (`https://github.com/UKGovernmentBEIS/inspect_ai`)
  - **Problem solved:** Reproducible, sandboxed evaluation of autonomous tool-using agents.
  - **Key capabilities:** Composable solvers/scorers, built-in sandboxing, rich trace viewer, public-interest benchmark compatibility.
  - **Known limitations:** Heavier setup than Promptfoo for simple prompt/extraction checks.
  - **License:** MIT License.
  - **Maintenance evidence:** Maintained by UK AI Security Institute (`UKGovernmentBEIS/inspect_ai`); exact star count/dates: `unknown`.
  - **Why worth considering:** Gold standard for `Maanak` when evaluating multi-step coding/tool-using agents.
  - **Comparison:** Stronger agentic sandbox evals than Promptfoo or DeepEval.

- **DeepEval** (`https://github.com/confident-ai/deepeval`)
  - **Problem solved:** Pytest-native RAG and LLM output unit testing.
  - **Key capabilities:** Faithfulness, hallucination, and RAG metrics inside `pytest`.
  - **Known limitations:** Heavy reliance on LLM-as-a-judge metrics can inflate eval token costs.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `confident-ai/deepeval`; exact star count/dates: `unknown`.
  - **Why worth considering:** Familiar `pytest` ergonomics for Python RAG projects.
  - **Comparison:** Narrower security/red-team scope than Promptfoo; less agent-sandbox rigor than Inspect AI.

---

## Category 11: Observability, Tracing & Monitoring

### 13-Criteria Scorecard
| Criterion | Langfuse (`langfuse/langfuse`) | Arize Phoenix (`Arize-ai/phoenix`) | OpenLLMetry (`traceloop/openllmetry`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | LLM tracing, cost/token tracking, prompt versioning, evals | OTel-native tracing, embedding/RAG visualization, evals | OpenTelemetry auto-instrumentation SDKs for LLMs/agents |
| 2. Architecture | Next.js/TS + Postgres + ClickHouse (self-hosted) | Python/TS + OTel collector + SQLite/Postgres | Pure OpenTelemetry Python/JS libraries |
| 3. Maturity & maintenance | High adoption; exact stars/dates: `unknown` | Active; exact stars/dates: `unknown` | Active; exact stars/dates: `unknown` |
| 4. Documentation | Very good | Good | Good OTel docs |
| 5. License | MIT core / Commercial Enterprise (`ee/`) | Elastic License 2.0 (ELv2 — source-available, not OSI) | Apache-2.0 |
| 6. Security | Self-hostable; enterprise RBAC/audit in `ee/` | Self-hostable | In-process instrumentation (sends to your OTel backend) |
| 7. Performance | Low async SDK overhead; ClickHouse scales well | Low OTel overhead | Very low OTel overhead |
| 8. Extensibility | OTel ingestion, SDKs, API | OTel-native | Exports to any OTel backend (Langfuse, Phoenix, Jaeger) |
| 9. Context efficiency | Tracks token/cost per trace & generation | Tracks spans & token counts | Tracks spans & token counts |
| 10. Tool interoperability | LangGraph, LlamaIndex, OpenAI, OTel | OTel, LlamaIndex, LangChain | Universal OTel standard |
| 11. Local model support | Yes (tracks Ollama/LiteLLM/custom) | Yes | Yes (Ollama, vLLM, etc.) |
| 12. Integration cost | Low SDK; Moderate self-host | Low | Very low |
| 13. Operational complexity | Moderate-High (Postgres + ClickHouse + Redis/S3) | Low (single Python/Docker) | Very low (library only) |

### Candidate Profiles
- **OpenLLMetry** (`https://github.com/traceloop/openllmetry`)
  - **Problem solved:** Vendor-neutral OpenTelemetry instrumentation for LLM calls, vector DBs, and agent frameworks.
  - **Key capabilities:** Auto-instruments OpenAI, Anthropic, Ollama, LangChain, Qdrant, etc., emitting standard OTel spans.
  - **Known limitations:** Instrumentation library only—requires a backend (or local JSON/console exporter) to view traces.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `traceloop/openllmetry`; exact star count/dates: `unknown`.
  - **Why worth considering:** Prevents observability vendor lock-in.
  - **Comparison:** Pairs with any backend (Langfuse, Phoenix, or existing OTel collectors).

- **Langfuse** (`https://github.com/langfuse/langfuse`)
  - **Problem solved:** Full-stack LLM observability, token/cost accounting, and prompt management.
  - **Key capabilities:** Nested agent traces, token/cost dashboards, dataset evals, OTel ingestion.
  - **Known limitations:** Self-hosting requires Postgres + ClickHouse; advanced RBAC/audit features gated in `ee/`.
  - **License:** MIT (core) / Commercial (`ee/`).
  - **Maintenance evidence:** Active repo `langfuse/langfuse`; exact star count/dates: `unknown`.
  - **Why worth considering:** Best full-featured OSS trace + cost dashboard for production AI products.
  - **Comparison:** Heavier infra than Phoenix; broader product feature set than Phoenix.

- **Arize Phoenix** (`https://github.com/Arize-ai/phoenix`)
  - **Problem solved:** Lightweight local/self-hosted OTel AI tracing and RAG debugging.
  - **Key capabilities:** Single-command local server, OTel native, span/eval UI.
  - **Known limitations:** Elastic License 2.0 (source-available, restricts offering as a managed third-party service).
  - **License:** Elastic License 2.0 (ELv2).
  - **Maintenance evidence:** Active repo `Arize-ai/phoenix`; exact star count/dates: `unknown`.
  - **Why worth considering:** Fast local trace inspection during development.
  - **Comparison:** Easier local spin-up than Langfuse, but ELv2 is less permissive than Apache-2.0/MIT.

---

## Category 12: Local Model Execution (for Shishya Intern Pool)

### 13-Criteria Scorecard
| Criterion | Ollama (`ollama/ollama`) | llama.cpp (`ggml-org/llama.cpp`) | vLLM (`vllm-project/vllm`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Turnkey local LLM daemon, model registry, OpenAI-compat API | Reference C/C++ GGUF inference engine & `llama-server` | High-throughput batched GPU inference server |
| 2. Architecture | Go wrapper/API over `llama.cpp` | Pure C/C++ (`ggml`) | Python/CUDA/C++ (PagedAttention) |
| 3. Maturity & maintenance | Very high adoption; exact stars/dates: `unknown` | Foundational OSS project; exact stars/dates: `unknown` | Industry standard GPU serving; exact stars/dates: `unknown` |
| 4. Documentation | Very clear CLI & API docs | Technical/flag-heavy docs | Comprehensive serving docs |
| 5. License | MIT (core CLI/backend; separate desktop app nuances) | MIT | Apache-2.0 |
| 6. Security | Localhost bind by default; verify model licenses | Localhost/in-process; minimal attack surface | Server auth/network hardening needed |
| 7. Performance | Fast single-user/Apple Silicon; lower concurrent batching | Fastest raw single-stream CPU/Metal/CUDA GGUF | Highest multi-request throughput on datacenter GPUs |
| 8. Extensibility | Modelfiles, OpenAI-compat API, tool calling | Grammar-constrained JSON (`GBNF`), bindings | OpenAI-compat API, LoRA, structured outputs |
| 9. Context efficiency | Configurable KV cache / context length | Exact KV-cache & grammar control | Prefix caching (APC) |
| 10. Tool interoperability | OpenAI API + Ollama API; native in most tools | OpenAI-compat `llama-server` | OpenAI-compat API |
| 11. Local model support | First-class (Mac/Linux/Windows) | First-class (everywhere) | Linux + NVIDIA/AMD GPUs (not Apple Silicon Metal primary) |
| 12. Integration cost | Zero (already installed locally) | Low | Moderate-High (GPU server) |
| 13. Operational complexity | Very low | Low | Moderate-High |

### Candidate Profiles
- **Ollama** (`https://github.com/ollama/ollama`)
  - **Problem solved:** Frictionless local model management and serving on developer machines (especially macOS Apple Silicon).
  - **Key capabilities:** One-command model pull/run, OpenAI-compatible HTTP API, Apple Metal acceleration, tool-calling support.
  - **Known limitations:** Not designed for high-concurrency multi-tenant GPU serving; model weights carry their own upstream licenses.
  - **License:** MIT License (core).
  - **Maintenance evidence:** Active repo `ollama/ollama`; **already installed locally** at `/usr/local/bin/ollama`; exact star count/dates: `unknown`.
  - **Why worth considering:** Zero-install, zero-friction primary engine for Sutra AI's `Shishya` intern pool on macOS.
  - **Comparison:** Much easier than raw `llama.cpp`; far better suited to Mac HQ than `vLLM`.

- **llama.cpp** (`https://github.com/ggml-org/llama.cpp`)
  - **Problem solved:** Portable, dependency-light GGUF inference with strict GBNF grammar-constrained outputs.
  - **Key capabilities:** CPU/Metal/CUDA support, `llama-server`, deterministic JSON/grammar sampling.
  - **Known limitations:** Manual GGUF management and flag tuning.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `ggml-org/llama.cpp`; exact star count/dates: `unknown`.
  - **Why worth considering:** Best fallback/embedded engine when strict grammar-constrained output or minimal binary footprint is needed.
  - **Comparison:** Powers Ollama under the hood; exposes finer-grained control.

- **vLLM** (`https://github.com/vllm-project/vllm`)
  - **Problem solved:** High-throughput, PagedAttention-based serving for concurrent production workloads on GPUs.
  - **Key capabilities:** Continuous batching, prefix caching, tensor parallelism, OpenAI-compatible API.
  - **Known limitations:** Requires Linux + dedicated GPUs; unsuitable for a macOS local laptop intern pool.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `vllm-project/vllm`; exact star count/dates: `unknown`.
  - **Why worth considering:** Production target if Sutra AI deploys self-hosted open-weight models on GPU servers.
  - **Comparison:** Overkill for local macOS `Shishya` interns; essential for GPU-cluster serving.

---

## Category 13: Prompt & Skill Management

### 13-Criteria Scorecard
| Criterion | Agent Skills (`agentskills/agentskills`) | DSPy (`stanfordnlp/dspy`) | Promptfoo (`promptfoo/promptfoo`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Portable `SKILL.md` folder standard for progressive skill disclosure | Declarative typed signatures + automated prompt/weight optimizers | YAML-versioned prompt matrices & regression testing |
| 2. Architecture | Plain Markdown (`SKILL.md` + YAML frontmatter + scripts) | Python programmatic modules (`Predict`, `ReAct`, `MIPROv2`) | YAML/JSON configs + Node.js CLI |
| 3. Maturity & maintenance | Open standard across Claude/Cursor/Codex; exact stars/dates: `unknown` | Mature research/prod framework; exact stars/dates: `unknown` | Widely adopted; exact stars/dates: `unknown` |
| 4. Documentation | Clear spec (`agentskills.io`) | Good tutorials & API docs | Strong docs |
| 5. License | Apache-2.0 (code) / CC-BY-4.0 (docs) | MIT | MIT |
| 6. Security | Plaintext auditable in Git; scripts require execution boundaries | Python code | Local YAML configs |
| 7. Performance | Zero runtime overhead | Optimization runs require many LLM calls | Fast matrix execution |
| 8. Extensibility | Arbitrary scripts/resources per skill folder | Custom modules & optimizers | Custom JS/Python assertions |
| 9. Context efficiency | Very high (progressive disclosure: load only when triggered) | High (compiles concise optimized prompts) | N/A (offline test harness) |
| 10. Tool interoperability | Supported across major coding agent harnesses | Python ecosystem | CLI / CI / Agent Skills |
| 11. Local model support | Model-agnostic | Strong (compiles prompts specifically for small local models) | Yes |
| 12. Integration cost | Zero (already Sutra AI's native pattern) | Moderate (requires labeled eval set) | Low |
| 13. Operational complexity | Very low (Git files) | Low-Moderate | Very low |

### Candidate Profiles
- **Agent Skills Standard (`SKILL.md`)** (`https://github.com/agentskills/agentskills`)
  - **Problem solved:** Standardized, Git-versioned, progressively disclosed agent capabilities without bloating system prompts.
  - **Key capabilities:** YAML frontmatter metadata + Markdown instructions + optional scripts; cross-harness portability.
  - **Known limitations:** Static instructions unless paired with an eval/optimization loop.
  - **License:** Apache-2.0 (code) / CC-BY-4.0 (docs).
  - **Maintenance evidence:** Active spec repo `agentskills/agentskills`; exact star count/dates: `unknown`.
  - **Why worth considering:** Already Sutra AI's constitutional standard (`.team/constitution.md` §10).
  - **Comparison:** Zero-overhead structural standard; complements Promptfoo (testing) and DSPy (automated tuning).

- **DSPy** (`https://github.com/stanfordnlp/dspy`)
  - **Problem solved:** Replacing brittle hand-tuned prompts with metric-driven compiled signatures—especially valuable for small local models.
  - **Key capabilities:** Typed Signatures, `ChainOfThought`/`ReAct`, `MIPROv2` optimizer.
  - **Known limitations:** Requires an objective evaluation dataset and optimization compute budget.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `stanfordnlp/dspy`; exact star count/dates: `unknown`.
  - **Why worth considering:** Ideal if `Shishya` local interns need compiled prompts to match cloud accuracy on structured tasks.
  - **Comparison:** Programmatic compiler vs. `SKILL.md`'s human-authored procedural playbooks.

- **Promptfoo** (`https://github.com/promptfoo/promptfoo`)
  - **Problem solved:** Versioning and regression-testing prompt variants across models.
  - **Key capabilities:** Side-by-side matrix testing across cloud and local models.
  - **Known limitations:** Tests prompts; does not optimize them automatically like DSPy.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `promptfoo/promptfoo`; exact star count/dates: `unknown`.
  - **Why worth considering:** Ensures prompt/skill edits do not regress quality.
  - **Comparison:** Complements `SKILL.md` as the CI verification gate.

---

## Category 14: Context Compression & Token Efficiency

### 13-Criteria Scorecard
| Criterion | `synap` (`skeleton`/`pack`/`ctx`) | LLMLingua (`microsoft/LLMLingua`) | `tiktoken` (`openai/tiktoken`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Deterministic AST body-stripping & token-budgeted repo packing | Learned small-LM prompt/KV-cache token pruning (3x–20x) | Fast Rust-backed BPE token counting |
| 2. Architecture | Local CLI + AST/Git graph | Python + small transformer (GPT-2/LLaMA/RoBERTa) | Rust core + Python bindings |
| 3. Maturity & maintenance | Installed locally; external stars/dates: `unknown` | Research-backed MS repo; exact stars/dates: `unknown` | Industry standard; exact stars/dates: `unknown` |
| 4. Documentation | Local `SKILL.md` verified | Good paper & GitHub docs | Minimal, clear README |
| 5. License | `unknown` | MIT | MIT |
| 6. Security | 100% deterministic local | Local model inference; risk of dropping critical syntax/negations | 100% deterministic local |
| 7. Performance | Fast CLI | Requires small-LM inference pass | 3x–6x faster than pure Python tokenizers |
| 8. Extensibility | CLI flags (`--budget`, etc.) | Integrates with LangChain/LlamaIndex | Library primitive |
| 9. Context efficiency | Very high for code (preserves exact signatures) | High for prose/RAG (lossy for code syntax) | Measurement primitive |
| 10. Tool interoperability | CLI | Python | Python |
| 11. Local model support | Model-agnostic | Runs local small models | Exact for OpenAI encodings; approximate for others |
| 12. Integration cost | Zero (already installed) | Moderate (Python + model weights) | Very low |
| 13. Operational complexity | Very low | Moderate (extra inference model in pipeline) | Very low |

### Candidate Profiles
- **`synap` (`skeleton` / `pack` / `ctx`)** (Local CLI: `/Users/nitrousoxide/.local/bin/synap`)
  - **Problem solved:** Lossless structural compression of source code by stripping function bodies while keeping signatures, types, and blast radius.
  - **Key capabilities:** Token-bounded context assembly without semantic corruption of code identifiers.
  - **Known limitations:** Code-focused; does not compress long unstructured prose documents.
  - **License:** `unknown`.
  - **Maintenance evidence:** Installed locally; external dates/stars: `unknown`.
  - **Why worth considering:** Deterministic code compression beats lossy statistical pruning for software engineering.
  - **Comparison:** Safer for code than LLMLingua (which can delete critical syntax tokens).

- **LLMLingua** (`https://github.com/microsoft/LLMLingua`)
  - **Problem solved:** Compressing massive unstructured RAG prose prompts using small language models.
  - **Key capabilities:** LLMLingua-2 task-agnostic token classification, 3x–20x compression ratios.
  - **Known limitations:** Lossy compression can break exact code syntax, JSON schemas, or subtle negations; adds small-LM latency.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `microsoft/LLMLingua`; exact star count/dates: `unknown`.
  - **Why worth considering:** Useful only for high-volume unstructured prose RAG pipelines.
  - **Comparison:** Inferior to AST-based stripping (`synap`, `Repomix --compress`) for code.

- **`tiktoken`** (`https://github.com/openai/tiktoken`)
  - **Problem solved:** Exact, fast local token-budget accounting before API calls.
  - **Key capabilities:** Fast Rust BPE tokenization.
  - **Known limitations:** Exact only for OpenAI BPE vocabularies (`o200k_base`, `cl100k_base`), approximate for Claude/Llama/Qwen.
  - **License:** MIT License.
  - **Maintenance evidence:** Active repo `openai/tiktoken`; exact star count/dates: `unknown`.
  - **Why worth considering:** Lightweight deterministic budget enforcement primitive.
  - **Comparison:** Measurement tool rather than a compressor.

---

## Category 15: Agent-to-Agent Communication

### 13-Criteria Scorecard
| Criterion | File-Native Inbox/Board (Sutra HQ Pattern) | Agent2Agent (`a2aproject/A2A`) | Agent Network Protocol (`agent-network-protocol/AgentNetworkProtocol`) |
| :--- | :--- | :--- | :--- |
| 1. Actual capabilities | Git-tracked async handoffs (`.team/inbox/*.md`, `board.md`, `meeting.md`) | Open HTTP/JSON-RPC/SSE protocol for cross-vendor agent discovery & task delegation | Decentralized DID-based internet-scale agent discovery & negotiation |
| 2. Architecture | Plaintext Markdown + Git + harness `send_message` | Agent Cards (`/.well-known/agent.json`) + Task lifecycle over HTTP | W3C DID + JSON-LD + E2E encrypted P2P |
| 3. Maturity & maintenance | Active in Sutra AI HQ | Linux Foundation / Google-initiated open spec; exact stars/dates: `unknown` | Emerging spec; exact stars/dates: `unknown` |
| 4. Documentation | `.team/constitution.md` §5 | Official spec & SDK docs | Spec docs on GitHub |
| 5. License | Internal repo pattern | Apache-2.0 | Apache-2.0 |
| 6. Security | Zero network surface; Git-auditable | Supports OAuth/enterprise auth over HTTP | DID-based cryptographic identity |
| 7. Performance | Instant local file I/O | HTTP/SSE network latency | Network + crypto negotiation overhead |
| 8. Extensibility | Arbitrary Markdown schemas | Task artifacts, streaming, push notifications | Protocol-level extensions |
| 9. Context efficiency | Very high (5-line summaries + file links) | Moderate (JSON-RPC task payloads) | Low-Moderate (JSON-LD metadata) |
| 10. Tool interoperability | Works with every CLI/agent harness | Cross-vendor (LangGraph, CrewAI, ADK, etc.) | Emerging |
| 11. Local model support | Model-agnostic | Model-agnostic | Model-agnostic |
| 12. Integration cost | Zero | Moderate (HTTP server + Agent Card per agent) | High |
| 13. Operational complexity | Zero | Moderate (networked services) | High |

### Candidate Profiles
- **File-Native Inbox/Board + Harness Messaging** (Sutra AI HQ native pattern)
  - **Problem solved:** Auditable, zero-infrastructure intra-team agent coordination.
  - **Key capabilities:** `.team/inbox/<agent>.md` staged handoffs, `.team/board.md` task locks, `.team/meeting.md` chronological log.
  - **Known limitations:** Scoped to a single workspace/repo; not meant for cross-organization internet-scale agent federation.
  - **License:** N/A (repo workflow pattern).
  - **Maintenance evidence:** Active in `/Users/nitrousoxide/ai-company-hq/.team/`.
  - **Why worth considering:** Zero daemons, zero ports, full Git audit trail.
  - **Comparison:** Beats A2A/ANP for local multi-department teams by eliminating HTTP server overhead.

- **Agent2Agent (`A2A`)** (`https://github.com/a2aproject/A2A`)
  - **Problem solved:** Interoperable task delegation between heterogeneous remote agents across vendors/clouds.
  - **Key capabilities:** Agent Cards for capability discovery, async task states, streaming/SSE, artifact exchange.
  - **Known limitations:** Overkill for same-machine subagents; requires HTTP endpoints and auth setup.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `a2aproject/A2A`; exact star count/dates: `unknown`.
  - **Why worth considering:** Standard choice if Sutra AI builds products that federate with external third-party agents over HTTP.
  - **Comparison:** More mature enterprise backing than ANP; complements MCP (MCP = agent-to-tool, A2A = agent-to-agent).

- **Agent Network Protocol (`ANP`)** (`https://github.com/agent-network-protocol/AgentNetworkProtocol`)
  - **Problem solved:** Decentralized agent-to-agent discovery and encrypted negotiation without central registries.
  - **Key capabilities:** W3C DID identity, JSON-LD semantic descriptions.
  - **Known limitations:** Early ecosystem adoption; high complexity.
  - **License:** Apache License 2.0.
  - **Maintenance evidence:** Active repo `agent-network-protocol/AgentNetworkProtocol`; exact star count/dates: `unknown`.
  - **Why worth considering:** Future watch-item for open decentralized agent marketplaces.
  - **Comparison:** Much higher complexity and lower adoption than A2A.

---

## Final Recommendation: Smallest, Strongest, Maintainable Stack (Vikram & Arjun)

**Policy:** **No new installs** in this phase. Maximize what is already installed locally and use plaintext/Git primitives wherever possible.

### 1. Core HQ Stack (Active / Already Available — Zero Installs)
| Layer / Categories Covered | Selected Component | Why This Wins (Smallest & Strongest) |
| :--- | :--- | :--- |
| **Git-Aware Context, Repo Indexing & Code Compression (Cats 3, 5, 6, 14)** | **`synap`** (`/Users/nitrousoxide/.local/bin/synap`) | Already installed; deterministically handles AST skeletons, Git blast radius, symbol graphs, token-budgeted `pack`/`ctx`, and local CoALA recall in one CLI. |
| **Local Model Execution for `Shishya` (Cat 12)** | **`ollama`** (`/usr/local/bin/ollama`) | Already installed; MIT core; turnkey Apple Silicon local serving with OpenAI-compatible API for Tier 0 intern offload. |
| **Memory, Prompt/Skill Mgmt & A2A Coordination (Cats 4, 13, 15)** | **File-Native CoALA + `SKILL.md` + `.team/`** | Zero daemons, 100% Git-auditable, cross-harness portable (`agentskills` standard), and enforces progressive disclosure. |
| **Deterministic Tooling & Runtime (Cats 1, 2, 8)** | **Existing Agent Harness + `uv` / `ruff` / `gh`** | Already installed; avoids heavy multi-agent frameworks (`LangGraph`/`CrewAI`) until a product explicitly requires stateful cyclic graphs. |

### 2. Deferred / On-Demand Additions (Require Explicit Human Approval Before Any Install)
Only add these when a concrete project hits a verified limit of the Core HQ Stack:
- **Cat 1 (Autonomous/Isolated Coding):** `Aider` (Apache-2.0) for lightweight Git-diff CLI automation, or `OpenHands` (MIT) only when container isolation is mandatory.
- **Cat 3 (External Repo Packing):** `Repomix` (MIT) when packing external repos with Secretlint secret redaction.
- **Cat 7 (Product RAG):** `LanceDB` (Apache-2.0) for zero-daemon embedded vector/hybrid search; `Qdrant` (Apache-2.0) if a network DB server is required.
- **Cat 8 (Custom Tool Servers):** `FastMCP` (Apache-2.0) only when a stateful cross-harness tool cannot be a simple CLI.
- **Cat 9 (Untrusted Code Execution):** `E2B` (Apache-2.0) for microVM sandboxing in deployed products.
- **Cat 10 (Assurance Evals & Red-Teaming):** `Promptfoo` (MIT) for CI prompt/security matrices + `Inspect AI` (MIT) for sandboxed agentic evals.
- **Cat 11 (Production Tracing):** `OpenLLMetry` (Apache-2.0) + `Langfuse` (MIT core) when deploying customer-facing LLM apps.
- **Cat 15 (External Agent Federation):** `A2A` (`a2aproject/A2A`, Apache-2.0) only when integrating remote third-party agents over HTTP.
