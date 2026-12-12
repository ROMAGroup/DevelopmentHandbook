# Testing

How every change proves it works. Applies to every language.

- A change in behavior comes with a test that fails without it. If that is not
  practical, the PR says why.
- Run the tests yourself before merging, and paste the result in the PR.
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
Game feel, visuals, audio and UI need people. When a PR changes them,
describe what to look at and attach a short clip or screenshot. See
[areas/game.md](../areas/game.md) and [areas/ui.md](../areas/ui.md). If it
needs a real device or clicking through, test it locally
([where-work-runs.md](where-work-runs.md)) and say what you saw.

## Test quality
- A test that cannot fail is not a test. Check it fails without the change:
  break the line it is about and watch it fail
  ([defect-patterns.md](defect-patterns.md)).
- Prefer randomized inputs with a fixed seed over a few hand-picked ones,
  so a hard-coded answer cannot pass.
- Attacks and past bugs get a named test each, so they never come back.
- Keep the fast tests fast: slow suites (long fuzzing, full evals) run after
  merge, per the tiers in [speed.md](speed.md#tiers).

## Open decisions
- Coverage target. Default: none; review judges it.
- How rendering is tested (golden images or manual review). No default; ask when
  the renderer exists.
- Performance budgets for engine code. See
  [areas/engine.md](../areas/engine.md).
