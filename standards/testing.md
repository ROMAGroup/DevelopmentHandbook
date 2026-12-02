# Testing

- Every change that alters behavior comes with a test that fails without it,
  unless the PR says why that is not practical.
- Run the tests yourself before asking for review, and paste the result in the
  PR.
- Never skip, ignore, or loosen a test to make CI pass. Fix the cause, or open
  an issue and say so in the PR.
- Rust: unit tests in the module (`#[cfg(test)]`), cross-module tests in
  `tests/`.
- Tests must be deterministic. Seed any randomness.

## Not decided yet
- TODO(Pranav): coverage expectations, if any.
- TODO(Pranav): how to test rendering, audio and game feel (manual checklist,
  golden images, playtests?).
- TODO(Pranav): performance and benchmark requirements for engine code.
