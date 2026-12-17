---
name: rag-and-evals
description: Build hybrid BM25 + semantic RAG pipelines with reranking, citations, and RAGAS/precision@k evals.
---
1. Chunk by semantic structure with overlap; preserve source metadata and line/page citations.
2. Combine BM25 lexical search with dense retrieval and cross-encoder reranking.
3. Measure retrieval precision@k, faithfulness, and answer relevance on a fixed eval set before shipping.
