# CI

Every repo with code runs CI on GitHub Actions on each pull request and on
pushes to `main`.

- CI runs the same commands a developer runs locally, listed in the repo's
  `AGENTS.md`. No CI-only checks that can't be run on a laptop.
- Minimum for Rust: `cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings`, `cargo test`. See [rust.md](rust.md).
- CI is fast. If it takes more than about ten minutes, split slow jobs so the
  quick ones report first.
- Red CI on `main` is fixed before anything else merges.
- A failing job gets one re-run at most. "Flaky" is not a root cause; fix it or
  open an issue.
- Pin actions to a major version (`actions/checkout@v4`). Never print secrets
  in logs.

Example Rust workflow, `.github/workflows/ci.yml`:

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: dtolnay/rust-toolchain@stable
        with:
          components: rustfmt, clippy
      - run: cargo fmt --check
      - run: cargo clippy --all-targets -- -D warnings
      - run: cargo test
```

## Decided by Pranav
- TODO(Pranav): which platforms CI builds on (Linux only, or also Windows and
  macOS). Depends on the game's platforms in About's
  [game.md](https://github.com/ROMAGroup/About/blob/main/game.md).
  Default: Linux only until a platform is chosen.
