# Defect patterns

Bugs that capable agents shipped here with green CI, found by later review.
Worth a look before you write a check, a gate, a permission rule or a test of
one. Every case: AgentEvals'
[reviews.md](https://github.com/ROMAGroup/AgentEvals/blob/main/docs/reviews.md).

## Guarded state
- **A rule guards the state, not one command.** List every way in (create,
  update, move, import, pull, merge, open) and test each. Locks and branch
  rules were skipped by import, pull and merge.
- **Judge incoming data by the receiver's rules.** A push's own rules file
  must not decide whether that push is allowed; a gate runs from `main`, not
  from the PR's copy.
- **A derived power ends with its source.** A permission held through a
  term-limited seat can't be handed to something permanent.
- **Every exclusion is a way around.** If a check skips a path or a size, show
  that content can't move out of there unchecked.
- **A control nobody enforces is advice.** Say what makes a gate binding, or
  that nothing does.

## Checks that read text
- Parse, then match: prefer a YAML parser or `git -z` to a regex. Expand
  `{a,b}` and `[x]`, resolve `..`, drop ignored spaces.
- Test every way to write the same thing (YAML's `on:` has three forms) and the
  near misses (a comment that mentions a job; another repo's `/pull/16`).
- A deny list needs every alias (`www.github.com`). Allow-list where you can.

## Tests that test something
- Break the line the test is about and watch it fail. If the fallback happens
  on the test machine anyway, check the attempt, not the end state.
- Feed tests a real file, or one the code wrote. Made-up rows hid a reader
  that crashed on every real one.
- **An invariant nothing exercises is untested.** Name the driver that makes
  the guarded thing happen, or add one, such as random input. "Blocks are never
  lost" passed 14 merges because no bot ever placed a block.
- Fixing a false positive: loosen just past the honest maximum, and plant a
  cheat that must still fail.

## Follow-through
- A warning gets fixed, an owner and a date, or becomes a failure. Never merge
  past the same one twice.
- A reviewer's failing tests go into the fix, not onto a branch.

## Caches
- The key holds every input to the result. A passport was reused after its PR
  moved to another base; a stat cache trusted a size and time that `cp -p`
  restores.
- Keep what lets the next run skip work: a mirror without refs fetched all
  history on every push.

## Edges
- Compare floats with a tolerance, and names with full case folding (`ς`/`σ`).
- `cmd | tee` needs `set -o pipefail`, or a crash is green.
- A negative size or empty range is a no-op. Far-apart integers overflow when
  subtracted: widen or saturate.
- A join or barrier needs a time-out. Tied timestamps need an id that grows.
- Code that runs real tools clears the user's settings (`SC_VAULT_*`) first.
- Shell scripts for Linux containers need `*.sh text eol=lf`.

## Open decisions
- Whether a second session reviews security PRs in every repo, not only
  SourceControl. Default: no.
- Whether CI fails on a warning a PR adds. Default: no.
