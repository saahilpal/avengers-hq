---
name: sql-database-craft
description: Iron Man & Black Widow's SQL & database weapon—use for schemas, migrations, and queries; enforces parameterized queries, indexes, transaction boundaries, and zero N+1 loops.
---

# SQL & Database Craft (Forge + Chaos Tech Weapon)

**Iron Man** designs lean schemas; **Black Widow** blocks SQL injection and data leaks.

## Rules
1. **Zero String Interpolation:** Always use parameterized queries (`$1`, `?`, ORM bindings)—never concatenate user input into SQL.
2. **Migrations & Indexes:** Keep schema changes reversible, add indexes for foreign keys and hot `WHERE`/`ORDER BY` columns, and check query plans (`EXPLAIN`) for full-table scans.
3. **Transactions & N+1:** Wrap multi-write state changes in atomic transactions and batch/join reads instead of querying inside loops.
