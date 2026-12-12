# Speed

Checks, docs and tooling must not slow work down as they grow. Every check
and every instruction costs time on every task, for every agent, forever.
Budgets are enforced by tools, so growth past them fails a PR instead of
going unnoticed.

## Budgets
| What | Budget | Enforced by |
|------|--------|-------------|
| One CI job on a PR | 5 minutes | `ci-budget` job ([ci.md](ci.md)) |
| A whole CI run, not counting time waiting for a runner | 10 minutes | `ci-budget` job |
| A repo's local check command, already built | 2 minutes | The author; paste the time if it is close |
| A repo's `AGENTS.md` | 10,000 bytes | `tools/repo_standard.py`, which also fails a PR workflow with no `ci-budget` job |
| A page in this handbook | 4,000 bytes | `tools/check.py` |

- Over budget means: make it faster, run less of it, or move it to a later
  tier. Never delete or weaken a check to fit, and never raise the number
  to fit.
- `ci-budget` also warns when a job takes over twice its usual time on
  `main`. A warning your PR caused is yours to fix before merging.

## Tiers
Every check runs in the earliest tier it fits, and in one tier only.

| Tier | When | Holds |
|------|------|-------|
| 1. Local loop | While working, in seconds | Format, lint, the tests of what you changed. |
| 2. Before merge | CI on the PR, inside the budgets | Everything that must never reach `main` broken. |
| 3. After merge | CI on `main`, nightly or by hand | Slow work: long fuzzing, other platforms, full evals, screenshots, releases. |

- A tier 3 failure is fixed first, like red CI on `main`
  ([ci.md](ci.md)): revert or fix before other work merges.
- Security checks stay in tier 2 unless they cannot fit the budget; then
  a short version stays in tier 2 and the long one runs in tier 3.

## Adding or growing a check
- Say in the PR what it catches that no existing check does, how long it
  takes (measured, not guessed) and its tier.
- Never run the same test twice in one CI run.
- Do only the work the change needs: CI skips a job when none of its inputs
  changed, and local commands offer a "changed only" mode once the full run
  is slow. Runs on `main` always do everything.
- Cache what is expensive to rebuild (dependencies, toolchains, build output).
- A check that only prints, and can never fail, is deleted or made to fail.
- If a check has never failed for a real reason in a year, ask whether it
  still earns its time.

## Instructions are a cost too
- `AGENTS.md` holds what the repo is, exact commands, and rules that differ
  from the handbook. Detail goes in a linked page, read only for tasks that
  need it.
- State a rule once, in one place, and link to it. Copies drift and are read
  twice.
- When you add a rule, look for one to delete or merge.

## Session cost
- Every model call re-reads the whole session, so a big tool output costs
  again on every later call. Measured: one 29-minute task re-read about
  195,000 tokens per call over 122 calls (AgentEvals docs/sessions.md).
- Read the part you need (`sed -n`, `grep`, `head`), not whole files or
  logs; look at a screenshot once, then describe it.
- Batch independent commands into one call; wait for events instead of
  `sleep` loops.

## Measuring
- Measure before optimising, and paste the numbers. A guess about what is
  slow is usually wrong.
- Every run's summary shows each job's time, its usual time and its slowest
  step. Dashboard's software health keeps the trend for repos that report
  to it.

## Open decisions
- Who may raise a budget. Default: only the studio lead, by asking for the
  change like any other handbook rule ([decisions.md](decisions.md)).
