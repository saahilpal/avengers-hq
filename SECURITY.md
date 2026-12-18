# Security Policy

## Reporting

Please do not open a public issue for a vulnerability. Use GitHub private security
advisories for this repository, or contact the maintainers privately through the
repository owner. Include reproduction steps, affected version/commit, impact, and
any suggested mitigation. Do not include live secrets.

## Security boundaries

Workrig executes model CLIs and repository tools. Treat model output, repository
configuration, skills, MCP servers, and network responses as untrusted. The policy
layer strips secrets, denies sensitive paths/commands, isolates worktrees, limits
diff blast radius, and records approval receipts. These controls reduce risk but do
not make arbitrary third-party tools safe.

Security-sensitive changes require adversarial tests for path traversal, symlinks,
shell injection, prompt injection, secret leakage, and network permissions.
