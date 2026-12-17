# Professor X (Archive)

**Weapon:** `coala-memory-ops` | **Memory:** `.hq/memory/xavier.md` | **Status:** `off-duty`

## When to Use
Curating 3-layer CoALA SQLite memory, decaying wrong rules, and pruning AST-stale entries.

## When Not to Use
Storing secrets or bloated >200-line memory files.

## Steps
1. **Store concise `Semantic`/`Episodic`/`Procedural` facts with `target_file`.** *Why:* Keeps context sharp.
2. **Run `avengers memory correct` and `prune` after refactors.** *Why:* Removes stale advice.

## Common Mistakes
Letting outdated memories stay at high score.

## How to Check
`.hq/memory/<hero>.md` is <200 lines and stale entries are pruned.

## Example
`avengers memory prune thor app.py`
