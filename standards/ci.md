# CI

Every repo with code runs CI on GitHub Actions on each pull request and on
pushes to `main`.

- CI runs the same commands a developer runs locally, listed in the repo's
  `AGENTS.md`. No CI-only checks that can't be run on a laptop.
- Minimum for Rust: `cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings`, `cargo test`. See [rust.md](rust.md).
- CI is fast, and stays fast: every workflow with its own jobs ends with the
  shared `ci-budget` job, which fails the run when a job passes 5 minutes or
  the run passes 10. It must `needs` every other job. Rules and tiers:
  [speed.md](speed.md).

  ```yaml
    budget:
      needs: [repo-standard, check]
      if: always()
      permissions:
        actions: read
        contents: read
      uses: ROMAGroup/DevelopmentHandbook/.github/workflows/ci-budget.yml@main
  ```
- Red CI on `main` is fixed before anything else merges.
- A failing job gets one re-run at most. "Flaky" is not a root cause; fix it or
  open an issue.
- Pin actions to a major version (`actions/checkout@v7`). Never print secrets
  in logs. Dependabot keeps those versions current (below).
- Every repo, code or not, runs the shared repo-standard check, which verifies
  the files [repos.md](repos.md) requires, that `CLAUDE.md` and `GEMINI.md`
  only import `AGENTS.md`, and that Markdown links resolve. Add this job to the
  repo's workflow (run it locally with `python3 tools/repo_standard.py <repo>`
  from this handbook):

  ```yaml
    repo-standard:
      uses: ROMAGroup/DevelopmentHandbook/.github/workflows/repo-standard.yml@main
  ```
- Every repo with a workflow or dependencies has `.github/dependabot.yml`
  ([template](../templates/dependabot.yml)): `github-actions` monthly, plus one
  entry per package manager it uses (`cargo`, `npm`, `pip`), grouped so each
  repo gets at most one update PR per ecosystem. Update PRs go through CI and
  review like any other PR.

Example Rust workflow, `.github/workflows/ci.yml`:

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  repo-standard:
    uses: ROMAGroup/DevelopmentHandbook/.github/workflows/repo-standard.yml@main
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: dtolnay/rust-toolchain@stable
        with:
          components: rustfmt, clippy
      - uses: Swatinem/rust-cache@v2
      - run: cargo fmt --check
      - run: cargo clippy --all-targets -- -D warnings
      - run: cargo test
  budget:
    needs: [repo-standard, check]
    if: always()
    permissions:
      actions: read
      contents: read
    uses: ROMAGroup/DevelopmentHandbook/.github/workflows/ci-budget.yml@main
```

## Decided by Pranav
- TODO(Pranav): which platforms CI builds on (Linux only, or also Windows and
  macOS). Depends on the game's platforms in About's
  [game.md](https://github.com/ROMAGroup/About/blob/main/game.md).
  Default: Linux only until a platform is chosen.
