# Speed

Every check and every instruction costs time on every task, for every agent,
forever. So they have budgets, and tools enforce them.

## Budgets
| What | Budget | Enforced by |
|------|--------|-------------|
| One CI job on a PR | 5 minutes | `ci-budget` job ([ci.md](ci.md)) |
| A whole CI run, without waiting for a runner | 10 minutes | `ci-budget` job |
| A repo's local check command, already built | 2 minutes | The author |
| A repo's `AGENTS.md` | 10,000 bytes | `tools/repo_standard.py` |
| A page in this handbook | 4,000 bytes | `tools/check.py` |

Over budget means: make it faster, run less of it, or move it to a later tier.
Never drop or weaken a check to fit. Only the studio lead raises a budget.
`ci-budget` also warns when a job takes over twice its usual time; a warning
your PR caused is yours to fix.

## Tiers
A check runs in the earliest tier it fits, and in one only.

| Tier | When | Holds |
|------|------|-------|
| 1 | While working, in seconds | Format, lint, tests of what changed |
| 2 | CI on the PR | What must never reach `main` broken, security checks included |
| 3 | After merge or nightly | Long fuzzing, other platforms, full evals, pictures, releases |

A tier 3 failure is fixed before anything else merges, like red CI on `main`.
If a security check can't fit tier 2, a short version stays there.

## Adding a check
- Say what it catches that nothing else does, how long it takes, measured, and
  its tier.
- CI skips a job when none of its inputs changed; `main` always runs all.
- Cache what is expensive to rebuild. Never run the same test twice in a run.
- A check that can't fail is deleted or made to fail.

## Instructions are a cost too
- An `AGENTS.md` holds what an agent can't find out by itself: what the repo
  is, exact commands, traps, and rules that differ from here. What only some
  tasks need goes on a page opened then, never on a "read first" list.
- Why: agents used to read 27 pages, 112 KB, before starting any task, and
  went by 4 to 9 of them ([model-upgrade.md](../improvement/model-upgrade.md)).

## Session cost
Every model call re-reads the whole session, so a large output costs again on
each later one. Print the part you need, batch independent commands, and wait
for events instead of sleeping.

## Measuring
Measure before you optimise. Before and after run at the same time on the same
machine, and the numbers go in the PR.
