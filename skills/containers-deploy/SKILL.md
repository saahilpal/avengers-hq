---
name: containers-deploy
description: Build minimal, non-root multi-stage containers with healthchecks and safe rollback procedures.
---
1. Use pinned base images, multi-stage builds, and a non-root `USER` in Dockerfiles.
2. Never bake `.env` or build secrets into image layers; inject at runtime only.
3. Define `HEALTHCHECK` and verify rollback steps before deploying.
