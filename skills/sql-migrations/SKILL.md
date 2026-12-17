---
name: sql-migrations
description: Write safe, reversible database schema migrations with indexes and copy-rehearsal verification.
---
1. Make migrations idempotent and reversible; avoid destructive column drops without backfill.
2. Add indexes for foreign keys and hot query predicates (`WAL` + `busy_timeout` for SQLite).
3. Rehearse migrations on a copy of the database before applying to production.
