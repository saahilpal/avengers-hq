# Skill Proposal: Local LLM Intern Routing (`core-shishya-local-intern-routing`)

## 1. Problem It Solves
Reduces cloud frontier API token spend by safely delegating high-volume, routine subtasks (log filtering, summarization, boilerplate/test scaffolding, JSON/Markdown formatting, draft extraction) to local model runners (`Shishya`).

## 2. Intended Users
All department agents (under supervisor verification); configured by `Arjun` (Forge) and monitored by `Vikram`.

## 3. Inputs and Outputs
- **Inputs:** Routine subtask payload, expected output schema, and local runner endpoint check (`ollama`, `llama.cpp`, `vLLM`, or `LM Studio`).
- **Outputs:** Verified draft artifact (with `local_llm: used (<model>)` or `local_llm: unavailable` fallback log).

## 4. Dependencies
- Local LLM runtime on host (detected: `ollama` at `/usr/local/bin/ollama`; fallback to cloud Tier 1 if daemon unreachable).

## 5. Permissions
- Localhost inference only (`127.0.0.1`). Interns have **zero** write/merge/human-comms authority.

## 6. Risks
- Hallucinated or malformed intern outputs. Mitigation: Mandatory supervisor verification before committing any intern output to `.team/` or project code.

## 7. How It Will Be Evaluated
- Graceful fallback rate = 100% when local daemon is offline.
- Zero unverified intern outputs committed.
- Measurable reduction in cloud token usage on Tier 0 batch tasks.
