# CI

Every repo with code runs CI on GitHub Actions on each pull request and on
pushes to `main`. CI is the gate every change passes before it merges.

## Rules
- CI runs the same commands a developer runs locally, listed in the repo's
  `AGENTS.md`. No CI-only check that can't be run on a laptop.
- Minimum for Rust: `cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings`, `cargo test` ([rust.md](rust.md)).
- CI stays fast: every workflow that runs its own jobs on pull requests ends
  with the shared `ci-budget` job (`budget` below), which fails a run that
  breaks the budgets in [speed.md](speed.md) or where a job it needs
  failed. Its `needs` lists every other job, so a job branch protection
  doesn't require still blocks the merge. The repo-standard check fails a
  workflow that lacks it.
- Red CI on `main` is fixed (or the cause reverted) before anything else
  merges. Whoever's change broke it owns the fix.
- A failing job gets one re-run at most. "Flaky" is not a root cause: fix
  it, or open an issue and say so in the PR. Never skip or quarantine a
  test to get green.
- A repo that publishes a GitHub Action or reusable workflow for other
  repos runs it in its own CI (a dry run if it would send anything). Why:
  Dashboard's `report-action` failed to load from day one and nobody knew
  until the first repo used it. GitHub loads every action in a job before
  it starts, even one whose step is skipped, so a broken action fails
  every user's job.
- **macOS testing is paused** (studio lead, 2026-12-18) until a Mac tester
  is hooked up: no workflow runs a macOS test job, and no rule waits on a
  macOS run. Turn a paused job off with a note on how to turn it back on,
  don't delete it, and keep macOS code and tests. A PR whose change differs on macOS says "macOS: not tested
  (paused)". Windows and Linux runs stay as they are.
- Pin actions to a major version (`actions/checkout@v7`); in a workflow that
  reads a secret, pin any not from ROMA or GitHub to a full commit id. Give
  workflows the least `permissions` they need. Text outsiders write (a PR
  title, a branch name) reaches a script through `env:`, never `${{ }}`.
  repo-standard checks these. Never print secrets in logs.
- Every repo, code or not, runs the shared repo-standard check: the files
  [repos.md](repos.md) requires, `CLAUDE.md` and `GEMINI.md` only importing
  `AGENTS.md`, Markdown links resolving (into this handbook and About too),
  and no doc naming a team member (only About's root `team.md` may;
  [decisions.md](decisions.md)). Locally: `python3 tools/repo_standard.py
  <repo> --org <folder of checkouts>` from this handbook.
- Every repo with a workflow or dependencies has `.github/dependabot.yml`
  ([template](../templates/dependabot.yml)): `github-actions` monthly, plus one
  entry per package manager it uses (`cargo`, `npm`, `pip`), grouped so each
  repo gets at most one update PR per ecosystem. Update PRs go through CI and
  review like any other PR.

## Example Rust workflow
`.github/workflows/ci.yml`:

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
    if: ${{ !cancelled() }}
    permissions:
      actions: read
      contents: read
    uses: ROMAGroup/DevelopmentHandbook/.github/workflows/ci-budget.yml@main
```

## Open decisions
- Which platforms CI builds on. Depends on the game's platforms in About's
  [game.md](https://github.com/ROMAGroup/About/blob/main/game.md).
  Default: Linux only; test other platforms locally
  ([where-work-runs.md](where-work-runs.md)).
