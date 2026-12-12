# Rust

Rust is ROMA's default language for the engine, the game and tools. Use
another language only when a repo has a reason (see
[other-languages.md](other-languages.md)).

## Every Rust repo
- `cargo fmt --check` passes. Unformatted code does not merge.
- `cargo clippy --all-targets -- -D warnings` passes.
- `cargo build` and `cargo test` pass before a PR is ready for review.
- Commit `Cargo.lock` for binaries and applications.
- The repo's `AGENTS.md` lists the exact build and test commands. Repos
  with several steps wrap them in one command (`cargo xtask check`).

## Writing code
- Prefer the simplest code that works. No abstraction until a second real use
  needs it.
- No `unwrap()` or `expect()` on input from files, the network or users.
  Return an error. They are fine in tests and for true invariants, with a
  message saying why it cannot fail.
- Errors say what failed and what to do about it, in words a user of the
  tool understands.
- Public items in a library crate get a doc comment.
- No `println!` for diagnostics in libraries. Return errors or log.
- Keep `unsafe` out of code unless the rules below allow it. Every `unsafe`
  block gets a `// SAFETY:` comment explaining why it is sound. A crate
  that needs none says `#![forbid(unsafe_code)]`.
- Leave no commented-out code and no `todo!()` in merged code. Open an issue
  instead.
- Speed claims come with numbers from a benchmark, before and after, on the
  same machine ([speed.md](speed.md#measuring)).

## Dependencies
- Every new crate is named in the PR description with why it is needed.
- Prefer widely used, maintained crates. Check the licence is compatible with
  the repo's (see [security.md](security.md)).
- Do not add a crate for something a few lines of code can do.
- Cryptography only from the libraries a repo has already vetted; adding one
  is a research task first.

## Open decisions
Defaults apply until decided ([decisions.md](decisions.md)).
- Edition and minimum Rust version. Default: latest stable, edition 2024.
- Nightly for engine work. Default: stable only.
- Where `unsafe` is allowed. Default: only in the engine's platform and
  graphics layers, reviewed hardest.
- Error crates. Default: `thiserror` in libraries, `anyhow` in binaries.
- Logging crate. Default: `tracing`.
- Who approves new dependencies. Default: the author, in self-review,
  naming the crate and reason in the PR.
