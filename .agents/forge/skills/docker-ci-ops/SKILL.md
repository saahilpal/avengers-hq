---
name: docker-ci-ops
description: Thor & Punisher's Docker and CI/CD weapon—use for Dockerfiles, Compose, and GitHub Actions; enforces multi-stage builds, non-root containers, pinned versions, and zero leaked secrets.
---

# Docker & CI/CD Ops (Forge + Chaos Tech Weapon)

**Thor** ships reproducible builds; **Punisher** closes CI/CD supply-chain and permission gaps.

## Rules
1. **Containers:** Use multi-stage builds, `.dockerignore`, pinned base tags, and a non-root `USER` in runtime stages. Never bake secrets or `.env` files into images.
2. **CI Pipelines:** Pin third-party Actions or tool versions, use minimal `permissions:` (`contents: read`), and never pass untrusted PR titles/bodies directly into shell `run:` interpolation.
3. **Verify:** Validate locally (`docker build`, `gh run view`) before claiming green.
