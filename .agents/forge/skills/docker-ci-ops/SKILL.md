---
name: docker-ci-ops
description: Configure minimal Dockerfiles, localhost-bound services, GitHub Actions CI, and MCP tool health/retry pipelines.
---

# docker-ci-ops

## When to Use
Editing `Dockerfile`, `.github/workflows/*.yml`, CI checks, or MCP tool infrastructure.

## When Not to Use
Application business logic with no infra/CI changes.

## Steps
1. **Pin base image tags and run containers as non-root bound to `127.0.0.1`.** *Why:* Reduces supply-chain and exposure risk.
2. **Run the same lint, unit, and eval checks in CI that run locally.** *Why:* Prevents local-only passes.
3. **Add timeouts, retries with backoff, and fallbacks to external tool calls.** *Why:* Prevents hung pipelines.

## Common Mistakes
Using `:latest` tags; binding debug servers to `0.0.0.0` without auth.

## How to Check
CI workflow syntax is valid and local check commands pass.

## Example
Add `ci.yml` running `ruff check .`, `validate-hq.py`, and `run_eval_suite.py`.
