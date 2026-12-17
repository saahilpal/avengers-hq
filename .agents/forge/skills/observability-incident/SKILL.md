---
name: observability-incident
description: Add structured JSON logs, correlation IDs, OpenTelemetry spans, SLO alerts, and incident postmortems.
---

# observability-incident

## When to Use
Instrumenting services, CLI pipelines, or debugging production/CI incidents.

## When Not to Use
Throwaway one-off scripts.

## Steps
1. **Emit structured JSON logs with `mission_id`/`request_id`, `duration_ms`, and `error_code`.** *Why:* Makes failures grep-able without guessing.
2. **Redact secrets and PII before writing any log or trace.** *Why:* Prevents credential leaks in log aggregators.
3. **Write a blameless root-cause note + regression test after any incident.** *Why:* Turns outages into permanent guards.

## Common Mistakes
Unstructured `print()` debugging left in prod; logging raw auth headers.

## How to Check
Logs parse as valid JSON with zero secret matches in `avengers audit`.

## Example
Add `duration_ms` and `error_code` to `events.jsonl` and verify with `jq`.
