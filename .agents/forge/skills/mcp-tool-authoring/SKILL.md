---
name: mcp-tool-authoring
description: Build, schema-validate, SHA-256 pin, and injection-scan stdio/HTTP MCP servers with zero context bloat. Do NOT use for plain local Python functions.
---

# mcp-tool-authoring

## When to Use
Creating new MCP tools, wiring `.mcp.json` servers, or auditing MCP tool schemas.

## When Not to Use
Internal helper functions that do not cross an agent-tool protocol boundary.

## Steps
1. Implement newline-delimited JSON-RPC 2.0 (`initialize`, `tools/list`, `tools/call`) with strict JSON input schemas.
2. Return actionable error envelopes (`ok`, `error_code`, `next_action`) and enforce read-only defaults where possible.
3. Pin all tool schema SHA-256 hashes in `.hq/.mcp-lock.json` and scan descriptions for injection/unicode smuggling.
4. Load tool schemas lazily via `avengers mcp load` and wrap tool outputs in `<untrusted_data>` tags.

## Common Mistakes
- Loading 50 MCP tool schemas at startup or skipping schema pinning (why: floods context and enables rug-pulls).

## How to Check
Run `avengers mcp health` and `avengers audit` with 0 schema drift or injection findings.

## Example
New `postgres` MCP tool starts read-only, pins its `tools/list` SHA-256, and wraps query results in CaMeL tags.
