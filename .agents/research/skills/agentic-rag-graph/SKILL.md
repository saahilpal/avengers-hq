---
name: agentic-rag-graph
description: Design multi-hop Agentic RAG with query decomposition, HyDE expansion, GraphRAG traversal, and SQL-vs-vector routing. Do NOT use for single-hop keyword search.
---

# agentic-rag-graph

## When to Use
Complex, multi-hop, or ambiguous queries needing iterative retrieval or entity-graph traversal.

## When Not to Use
Single-document lookups solvable in one hybrid search pass.

## Steps
1. Decompose multi-part queries into atomic sub-queries or HyDE hypothetical answers.
2. Route structured filters to SQL and unstructured semantics to Hybrid/GraphRAG.
3. Evaluate retrieved context sufficiency; loop with a refined query (capped at 3 hops) if gaps remain.
4. Cite exact document spans and mark missing facts `unknown`.

## Common Mistakes
- Unbounded retrieval loops or answering before checking sufficiency (why: burns tokens and hallucinates).

## How to Check
Trace hop count (<=3), verify each claim cites a retrieved span, and check multi-hop recall.

## Example
Query spanning billing + auth tables routes SQL for account status and GraphRAG for policy rules.
