---
name: git-commit-writer
description: Draft clean conventional commits and PR descriptions with verified test plans from staged git diffs.
---
1. Inspect `git diff --cached` and `git status` before writing any message.
2. Use `<type>(<scope>): <imperative summary>` under 72 chars; explain why, not just what.
3. Include only test/lint commands actually executed and observed passing.
