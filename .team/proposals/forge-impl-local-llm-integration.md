# Skill Proposal: Implementation & Shishya Local LLM Integration (`forge-impl-local-llm-integration`)

## 1. Problem It Solves
Standardizes clean, incremental feature implementation and safe, cost-aware integration of the `Shishya` local LLM pool (`ollama`, `llama.cpp`, `vLLM`, `LM Studio`) with deterministic fallbacks.

## 2. Intended Users
- Primary: `Arjun` and `Tejas` (Forge).
- Secondary (with board permission): `Shishya` supervisor workflows across departments.

## 3. Inputs and Outputs
- **Inputs:** Approved ADR/architecture spec from `Arjun`, frozen acceptance criteria on `.team/board.md`, and local runner endpoint/config (if present).
- **Outputs:** Modular implementation code, `Shishya` adapter/routing hooks with schema validation and `local_llm: unavailable` fallback, plus supervisor verification checks.

## 4. Dependencies
- Target repo language/runtime toolchain; optional local LLM runner (`ollama`, `llama.cpp`, `vLLM`, or `LM Studio`)—never required for core system correctness.

## 5. Permissions
- Read/write access to target repo source and test files within task scope.
- Read-only probe of local LLM runner health endpoints; no unapproved package installs.

## 6. Risks
- Silent quality degradation from unverified local-model outputs, or hard crashes when no local runner is active. Mitigation: mandatory deterministic schema/output validation by supervisor and clean `local_llm: unavailable` fallback.

## 7. How It Will Be Evaluated
- 100% graceful handling when local LLM runner is offline (`local_llm: unavailable` logged, no crash).
- Zero unvalidated `Shishya` outputs committed or passed downstream; clean `pass@1` on unit/integration tests.
