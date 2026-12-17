---
name: sql-migrations
description: Write reversible migrations and rehearse them on a copy before main DB.
---

# sql-migrations

## When to Use
Any database schema change.

## When Not to Use
Read-only SELECT queries.

## Steps
1. Read target state/files before acting.
2. Run: `cp app.db /tmp/test.db && sqlite3 /tmp/test.db < migration.sql`
3. Verify output before reporting.

## Typical AI Mistakes
- Irreversible DROP/ALTER without testing on a copy.

## Check
Up and down migration tested on copy.
