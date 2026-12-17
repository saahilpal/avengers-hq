---
name: observability-logs
description: Add structured logging, correlation IDs, healthchecks, and actionable error telemetry.
---
1. Emit structured JSON logs with `run_id`/request correlation IDs and explicit error codes.
2. Never log PII, auth headers, or secrets; redact sensitive fields at the boundary.
3. Expose deterministic health/readiness checks and surface actionable failure context.
