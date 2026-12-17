---
name: llm-evals-structured-io
description: Enforce constrained JSON schemas, deterministic code evaluators, and calibrated LLM-as-judge rubrics BEFORE deploying prompts. Do NOT use for deterministic unit tests.
---

# llm-evals-structured-io

## When to Use
Building LLM pipelines, structured tool outputs, or automated grading/eval harnesses.

## When Not to Use
Purely deterministic Python/TS functions with no LLM calls.

## Steps
1. Define strict JSON schemas / typed dataclasses for every LLM output boundary.
2. Validate outputs fail-closed (reject malformed JSON or invalid enums; never coerce silently).
3. Pair fast deterministic code evaluators (regex, schema, AST) with calibrated 0-2 judge rubrics.
4. Lock tuning and held-out datasets before iterating prompts.

## Common Mistakes
- Parsing free-form prose with fragile regexes or trusting self-evaluation (why: breaks silently on drift).

## How to Check
Run the locked eval suite and verify 0 schema violations and consistent pass rates across runs.

## Example
Stage-2 review judge scores 4 dimensions `0..2` in strict JSON and vetoes below `6/8`.
