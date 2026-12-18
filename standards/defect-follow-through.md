# Defect patterns: coverage and follow-through

Bugs that got through because a check could not reach them, a warning had
no owner, or a PR said one thing and did another. Part of
[defect-patterns.md](defect-patterns.md).

## Rules
- **A PR description is a claim; review it against the diff.** For each
  thing the description says the change does or refuses, find the line
  that does it. Seen: Driftlight #11 said placing a block on a spawn is
  refused; the merged code instead deleted any block on a spawn when a
  fighter came back, so blocks vanished. Review read the description.
- **A check nothing can reach tests nothing.** For every invariant
  check, name the driver that makes the guarded thing happen (a bot, a
  test helper, random input). If no driver presses a button or reaches a
  state, add one that does, such as a random-input player. Seen: "blocks
  are never made or lost" passed 14 merges because the bots never placed
  a block; random-button matches failed it 22 times in 200.
- **Plant the bug a check exists for** and confirm the full run, not only
  a unit test, reports it.
- **A warning nobody owns is noise.** A warning that a PR does not fix is
  fixed in the next PR, gets an issue with an owner and a date, or becomes
  a failure once its cause is known. Never merge past the same warning
  twice without one of those: compare the head's warnings with `main`'s
  last run and name each repeat in the PR. Seen: Driftlight's playtest warned that bots
  stalled in a third of matches for 14 merges; the cause was two bot
  deadlocks, fixed in an afternoon.
- **When a warning becomes a failure, make it fail only when sure**
  (an interval wholly past the limit, not one unlucky sample), and keep
  the warning for small runs.
- **Reviewer tests belong in the fix, not on a branch.** A reviewer puts
  failing tests in the `notes` of the review record, and the fix carries
  them into `main`. Seen: of 91 ROMAGroup
  branches, 70 held nothing `main` lacked, mostly reviewer test branches,
  and some held tests that never landed ([git.md](git.md#branch-hygiene)).

## Open decisions
- Whether every repo's CI fails on warnings that a PR introduces (compare
  with `main`). Default: no; follow the warning rule above by hand.
