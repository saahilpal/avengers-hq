---
name: rag-hybrid-rerank
description: Build production RAG with semantic/AST chunking, Hybrid Dense + BM25 + RRF (k=60), Cross-Encoder reranking, and RAGAS evals. Do NOT use for simple SQL lookups.
---

# rag-hybrid-rerank

## When to Use
Building or tuning retrieval-augmented generation over docs, codebases, or knowledge bases.

## When Not to Use
Deterministic exact-key SQL or filesystem lookups where retrieval is unnecessary.

## Steps
1. Chunk by structure (AST for code, headers for Markdown, parent-child windows) with source/ACL metadata.
2. Run parallel Dense vector search + BM25 lexical search; fuse via Reciprocal Rank Fusion (`k=60`).
3. Rerank top 50 candidates with a Cross-Encoder down to top 3-5 chunks before generation.
4. Measure Context Precision, Context Recall, Faithfulness, and Answer Relevancy (RAGAS).

## Common Mistakes
- Fixed-size 1000-char splitting without parent context or reranking (why: causes context cliffs and noisy top-k).

## How to Check
Run RAGAS evals on a golden Q&A set and verify Faithfulness and Context Precision meet baseline.

## Example
Hybrid FTS5 BM25 + vector search -> RRF(k=60) -> BGE reranker top-5 -> cited response.
