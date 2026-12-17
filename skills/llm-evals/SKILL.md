---
name: llm-evals
description: Build deterministic code evaluators, LLM-as-judge rubrics, and error-discovery datasets for AI systems.
---
1. Prefer deterministic code evals (regex, AST, JSON schema, exact assertions) before LLM judges.
2. Split evals into tuning and unseen held-out sets; guard against overfitting or test tampering.
3. Log failure modes systematically and run error discovery on real traces.
