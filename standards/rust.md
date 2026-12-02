# Rust

Rust is ROMA's default language for the engine, the game and tools. Use
another language only when a repo has a reason (see
[other-languages.md](other-languages.md)).

## Every Rust repo
- `cargo fmt --check` passes. Unformatted code does not merge.
- `cargo clippy --all-targets -- -D warnings` passes.
- `cargo build` and `cargo test` pass before a PR is ready for review.
- Commit `Cargo.lock` for binaries and applications.
- The repo's `AGENTS.md` lists the exact build and test commands.

## Writing code
- Prefer the simplest code that works. No abstraction until a second real use
  needs it.
- No `unwrap()` or `expect()` on input from files, the network or users.
  Return an error. They are fine in tests and for true invariants, with a
  message saying why it cannot fail.
- Public items in a library crate get a doc comment.
- No `println!` for diagnostics in libraries. Return errors or use the
  repo's logging (TODO(Pranav) below).
- Keep `unsafe` out of code unless the rules below allow it. Every `unsafe`
  block gets a `// SAFETY:` comment explaining why it is sound.
- Leave no commented-out code and no `todo!()` in merged code. Open an issue
  instead.

## Dependencies
- Every new crate is named in the PR description with why it is needed.
- Prefer widely used, maintained crates. Check the licence is compatible with
  the repo's (see [security.md](security.md)).
- Do not add a crate for something a few lines of code can do.

## Decided by Pranav
- TODO(Pranav): Rust edition and minimum supported Rust version (MSRV).
  Default until decided: latest stable, edition 2024.
- TODO(Pranav): stable only, or nightly allowed for engine work?
  Default: stable only.
- TODO(Pranav): where `unsafe` is allowed. Default: only in the engine's
  platform and graphics layers, reviewed by Pranav.
- TODO(Pranav): error handling crates. Default: `thiserror` in libraries,
  `anyhow` in binaries.
- TODO(Pranav): logging crate. Default: `tracing`.
- TODO(Pranav): who approves new dependencies. Default: the PR reviewer.
