---
name: containers-and-deploy
description: Build minimal multi-stage Dockerfiles, healthchecks, and reproducible CLI/service packaging. Do NOT use for pure library functions.
---

# containers-and-deploy

## When to Use
Containerizing services, configuring dev/prod Dockerfiles, or packaging CLI/dev tools.

## When Not to Use
Pure Python/TS library edits with no container or deployment boundary.

## Steps
1. Use multi-stage builds, pinned base image tags, non-root `USER`, and explicit `HEALTHCHECK`.
2. Keep secrets out of image layers and verify build + startup locally.
3. Run: `docker build --check . || ruff check .`

## Typical AI Mistakes
- Using `:latest` tags, running containers as `root`, or baking `.env` secrets into `COPY . .`.

## Check
Container builds cleanly, runs as non-root, and passes healthcheck.
