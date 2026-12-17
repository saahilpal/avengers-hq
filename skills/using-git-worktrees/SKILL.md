---
name: using-git-worktrees
description: Isolate code writes in dedicated worktrees with clean base refs and zero secret symlinks.
---
1. Branch from a clean `HEAD` and record `refs/workrig/pre/<run_id>`.
2. Copy `.worktreeinclude` files safely; never symlink `.env` or `node_modules`.
3. Verify tests pass inside the worktree before merging back.
