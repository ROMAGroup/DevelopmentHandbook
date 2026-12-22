# Rust

ROMA's default language for the engine, games and tools.

- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` pass. The repo's `AGENTS.md` has the exact commands.
- No abstraction before a second real use needs it.
- No `unwrap()` or `expect()` on input from files, the network or users. In
  tests and for true invariants they are fine, with a message saying why it
  can't fail.
- An error says what failed and what to do about it, in the user's words.
- Libraries return errors or log; they don't `println!`. Public items get a doc
  comment.
- A crate that needs no `unsafe` says `#![forbid(unsafe_code)]`. Every
  `unsafe` block has a `// SAFETY:` comment that says why it is sound.
- No `todo!()` and no commented-out code in `main`.
- Commit `Cargo.lock` for binaries.

## Dependencies
- Name each new crate in the PR with why. Prefer widely used, maintained ones
  with a compatible licence ([security.md](security.md#dependencies-and-licences)),
  and don't add one for a few lines of code.
- Cryptography comes only from libraries the repo has vetted; another one is a
  research task first.

## Open decisions
- Edition and Rust version. Default: latest stable, edition 2024, no nightly.
- Where `unsafe` is allowed. Default: the engine's platform and graphics
  layers.
- Common crates. Default: `thiserror` in libraries, `anyhow` in binaries,
  `tracing` for logs.
