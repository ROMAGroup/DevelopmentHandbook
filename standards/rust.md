# Rust

Rust is ROMA's default language. Other languages are allowed when a repo has a
reason; that repo's `AGENTS.md` says which and why.

## Baseline
- Format with `cargo fmt`. Unformatted code does not merge.
- `cargo clippy --all-targets` must have no warnings in changed code.
- `cargo build` and `cargo test` pass before a PR is ready for review.
- Commit `Cargo.lock` for binaries and applications.

## Not decided yet
- TODO(Pranav): Rust edition and minimum supported Rust version (MSRV).
- TODO(Pranav): stable only, or nightly allowed (e.g. for engine work)?
- TODO(Pranav): rules for `unsafe` (allowed where, and how it is documented).
- TODO(Pranav): error handling convention (e.g. `thiserror` for libraries,
  `anyhow` for binaries, or something else).
- TODO(Pranav): how new dependencies are approved.
- TODO(Pranav): workspace layout for the engine and game.
