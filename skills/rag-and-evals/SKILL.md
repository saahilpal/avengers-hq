---
name: rag-and-evals
description: Build production RAG (structure chunking, hybrid BM25+dense RRF, rerank) and calibrated LLM/RAGAS evals. Do NOT use for plain SQL lookups.
---

# rag-and-evals

## When to Use
Building AI retrieval, agentic search, structured LLM outputs, or RAG/LLM evaluation pipelines.

## When Not to Use
Deterministic exact-key SQL or filesystem lookups with no LLM/retrieval step.

## Steps
1. Chunk by AST/headers/parent-child windows; run hybrid BM25 + dense search with RRF (`k=60`) and rerank top 5.
2. Enforce strict JSON schemas on LLM outputs; fail closed on malformed responses.
3. Run: `python3 -B -m unittest discover -p "test_*eval*.py"`

## Typical AI Mistakes
- Fixed 1000-char splitting with no reranker or claiming quality without RAGAS/golden-set evals.

## Check
Faithfulness, context recall, and JSON schema validation pass on golden eval cases.
