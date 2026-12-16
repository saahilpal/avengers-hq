---
name: go-rust-craft
description: Iron Man & Thor's Go & Rust systems weapon—use for Go or Rust services and CLIs; enforces explicit error handling, context propagation, `go vet`/`cargo clippy`, and `go test`/`cargo test`.
---

# Go & Rust Craft (Forge Tech Weapon)

**Iron Man** & **Thor** build fast, safe systems code without hidden panics.

## Rules
1. **Go:** Always check returned `err`, wrap with `fmt.Errorf("...: %w", err)`, propagate `context.Context`, and avoid goroutine leaks. Verify with `go vet ./...` and `go test ./...`.
2. **Rust:** Avoid `.unwrap()` / `.expect()` in production paths—propagate `Result` with `?` and clear context. Verify with `cargo clippy` and `cargo test`.
3. **Verify:** Run `avengers verify` after your final edit.
