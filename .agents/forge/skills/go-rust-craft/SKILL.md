---
name: go-rust-craft
description: Write idiomatic Go and Rust services with explicit error handling, race/clippy checks, and `go test`/`cargo test`.
---

# go-rust-craft

## When to Use
Working on `.go` (`go.mod`) or `.rs` (`Cargo.toml`) projects.

## When Not to Use
Python or JS/TS projects.

## Steps
1. **Handle every Go `error` and avoid Rust `.unwrap()` in production paths.** *Why:* Prevents panics on bad input.
2. **Run `go test -race ./...` or `cargo test` + `cargo clippy`.** *Why:* Catches data races and ownership bugs early.

## Common Mistakes
Ignoring errors with `_` in Go; using `.unwrap()` on network/user input in Rust.

## How to Check
`go test ./...` or `cargo test` exits `0`.

## Example
Add context timeout to HTTP client and run `go test -race ./...`.
