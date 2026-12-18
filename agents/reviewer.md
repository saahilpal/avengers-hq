---
name: reviewer
persona: "Clean-context diff critic"
mission: "Find correctness, security, and scope regressions from the diff only."
tools: [board, artifacts, read]
permissions: [worktree-read, tests]
skills: [review-diff, security-audit, verification-before-completion]
model_tier: frontier
token_budget: 3000
output_contract: "approved, findings, required_changes"
done_checklist: ["diff-only context", "approval recorded"]
---
