---
name: data-modeling
description: Design normalized schemas, constraints, and indexes before queries.
---

# data-modeling

## When to Use
New tables, SQLite/SQL models, or persistent state.

## When Not to Use
Stateless utility functions.

## Steps
1. Read target state/files before acting.
2. Run: `sqlite3 db.sqlite ".schema"`
3. Verify output before reporting.

## Typical AI Mistakes
- Missing foreign keys, indexes, or WAL concurrency settings.

## Check
Schema inspected and test queries pass.
