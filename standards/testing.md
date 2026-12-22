# Testing

- A change in behaviour comes with a test that fails without it: break the line
  it is about and watch. A bug fix reproduces the bug first. If a test isn't
  practical, the PR says why.
- Never skip, ignore or loosen a test to get green. Fix the cause, or open an
  issue and say so in the PR.
- Tests are deterministic, offline and need no secret: seed randomness, never
  depend on the clock, the network or the order, and use made-up data in the
  repo.
- Prefer random inputs with a fixed seed to a few picked by hand, so that a
  hard-coded answer can't pass.
- Each attack and each past bug keeps a named test.
- Slow suites (long fuzzing, full evals) run after merge
  ([speed.md](speed.md#tiers)).
- In Rust: unit tests in the module, tests of the public API in `tests/`,
  benchmarks in `benches/`.

Code can't judge game feel, visuals or audio. A PR that changes them says what
to look at, with a clip or screenshot ([game.md](../areas/game.md),
[ui.md](../areas/ui.md)).

## Open decisions
- Coverage target. Default: none; the review judges.
- How rendering is tested. No default; ask when the renderer exists.
