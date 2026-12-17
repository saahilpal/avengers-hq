---
name: ci-cd-pipelines
description: Build fast, tamper-resistant CI/CD workflows with pinned actions, linting, and deterministic test gates.
---
1. Run fast static checks (`ruff`, typecheck) before slower integration suites.
2. Pin third-party GitHub Actions and verify tests run without host-specific assumptions.
3. Protect eval suites and guard scripts from silent PR tampering.
