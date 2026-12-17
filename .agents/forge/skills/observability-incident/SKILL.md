---
name: observability-incident
description: Add structured JSON logs, OpenTelemetry trace IDs, Sentry error context, SLO alerts, and incident runbooks. Do NOT use for one-off CLI scripts.
---

# observability-incident

## When to Use
Instrumenting services for production debugging, latency tracking, or incident triage.

## When Not to Use
Throwaway scripts or simple local utilities with no service boundary.

## Steps
1. Emit structured JSON logs with `ts`, `level`, `trace_id`, `task_id`, and redacted secrets.
2. Propagate OpenTelemetry trace/span IDs across HTTP, queues, and DB calls.
3. Capture actionable errors in Sentry/alerts with user/tenant IDs (no PII/secrets) and SLO thresholds.
4. Document symptom -> check -> mitigation in a short runbook.

## Common Mistakes
- Logging raw request headers/tokens or unstructured `print()` spam (why: leaks secrets and hides root cause).

## How to Check
Verify logs parse as valid JSON, `trace_id` correlates end-to-end, and secrets are redacted.

## Example
API middleware injects `trace_id`, logs duration + status in JSON, and redacts `Authorization` headers.
