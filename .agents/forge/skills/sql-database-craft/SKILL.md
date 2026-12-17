---
name: sql-database-craft
description: Design safe SQL schemas, SQLite WAL mode, connection pooling, parameterized queries, and indexed migrations.
---

# sql-database-craft

## When to Use
Writing SQL queries, migrations, `sqlite3` WAL setup, or database pooling (`db.py`).

## When Not to Use
In-memory data structures with no database.

## Steps
1. **Always use parameterized queries (`?` / `$1`), never string formatting.** *Why:* Prevents SQL injection.
2. **Enable `PRAGMA journal_mode=WAL` and `busy_timeout` for concurrent SQLite.** *Why:* Prevents `database is locked` errors.
3. **Wrap multi-step writes in explicit transactions.** *Why:* Prevents partial corrupt state on crash.

## Common Mistakes
f-string SQL queries; opening SQLite connections without `busy_timeout` or closing them.

## How to Check
Integration test exercises concurrent reads/writes and passes.

## Example
Set `WAL` mode + `timeout=30.0` in `db.py` and test concurrent writes.
