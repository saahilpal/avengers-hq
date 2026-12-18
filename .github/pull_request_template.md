## Outcome

What user problem does this solve?

## Safety and scope

- [ ] Existing tests were not weakened or rewritten.
- [ ] No secrets, `.env*`, `.workrig/`, or `.worktrees/` are included.
- [ ] Policy, worktree, and rollback invariants remain intact.

## Verification

```text
ruff check .
python3 -m unittest discover -s tests -v
```

Benchmark impact (if applicable):
