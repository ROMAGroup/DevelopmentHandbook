# Testing

- A change in behavior comes with a test that fails without it. If that is not
  practical, the PR says why.
- Run the tests yourself before asking for review, and paste the result in the
  PR.
- Never skip, ignore or loosen a test to make CI pass. Fix the cause, or open
  an issue and say so in the PR.
- Tests are deterministic. Seed any randomness and never depend on the clock,
  network or test order.
- Tests run offline with no secrets. Use fake sample data in the repo (for
  example `tests/fixtures/`), never real studio data.
- A test for a bug fix reproduces the bug first.

## Rust
- Unit tests live in the module under `#[cfg(test)]`.
- Tests across modules or of the public API go in `tests/`.
- Benchmarks go in `benches/` and are not part of `cargo test`.

## What code cannot check
Game feel, visuals and audio need people. When a PR changes them, describe
what to look at and attach a short clip or screenshot. See
[areas/game.md](../areas/game.md).

## Decided by Pranav
- TODO(Pranav): coverage target, if any. Default: none; review judges it.
- TODO(Pranav): how rendering is tested (golden images or manual review).
- TODO(Pranav): performance budgets for engine code. See
  [areas/engine.md](../areas/engine.md).
