---
name: database-migrations-safe
description: Execute zero-downtime expand-and-contract database schema migrations with idempotent checks and rollback plans.
---

# database-migrations-safe

## When to Use
Altering SQLite/Postgres/MySQL tables, columns, indexes, or constraints in existing databases.

## When Not to Use
In-memory objects or brand-new throwaway test schemas.

## Steps
1. **Expand first: add nullable columns/tables before switching readers/writers.** *Why:* Avoids breaking running code during rollout.
2. **Make migrations idempotent (`IF NOT EXISTS` / `PRAGMA table_info` checks).** *Why:* Safe to re-run after crash.
3. **Backfill in batches and contract old columns only after verification.** *Why:* Enables safe rollback.

## Common Mistakes
Dropping or renaming live columns in one step; skipping `busy_timeout` on SQLite.

## How to Check
Migration runs twice idempotently against a populated DB without data loss.

## Example
Check `PRAGMA table_info(memories)` before `ALTER TABLE memories ADD COLUMN supersedes INTEGER`.
