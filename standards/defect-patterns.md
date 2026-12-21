# Defect patterns

Bugs agents in this org actually shipped, found by independent review
after self-merge, as rules that stop them coming back. Each rule names the
pattern; the review ledger in
[AgentEvals reviews.md](https://github.com/ROMAGroup/AgentEvals/blob/main/docs/reviews.md)
holds every case.

## Guarded state: every path, trusted rules
- **A rule guards the state, not one command.** List every way the guarded
  thing can change (create, update, move, import, pull, merge, open) and
  test the rule on each. Seen: seats changed by moving a position instead
  of appointing; locks and branch rules skipped by import, pull and merge;
  a draft opened by someone who could no longer propose.
- **Read rules from the receiving side, never from the incoming data.** A
  push's own `.sc-governance` must not decide whether that push is allowed.
- **Derived powers must not outlive their source.** A permission held
  through a term-limited seat cannot be handed to something permanent.
- **A control nobody enforces is advisory.** A status check no branch rule
  requires blocks nothing: large PRs merged with the review gate pending.
  When you add a gate, say what makes it binding, or that nothing does.
- **Never let the code under review judge itself.** A gate, test or check
  must run from `main`, not from the PR's copy.
- **Every exclusion is a way around.** If a check skips some paths or
  sizes, make sure content can't move out of them unchecked (a rename
  from `results/` to `src/`), and that a merge can't carry new changes.

## Checks that read text
- **Test every way to write the same thing.** YAML `on:` has key, list and
  inline forms; a name can be a word, a handle or an email; Git quotes odd
  paths unless you pass `-z`. Write one test per form.
- **Test the near misses too.** A comment that mentions a job is not the
  job; `Revert "Add a thing to the menu"` is not a revert of "Add a thing";
  another repo's `/pull/16` is not this repo's #16.
- **Parse or normalise, then match.** Expand `{a,b}` and `[x]` classes,
  drop ignored spaces, resolve `..` and absolute paths. Seen: `{./a}`,
  `[.]/a`, `#[ ignore ]`.
  Prefer parsers (YAML, `git -z`) to regex.
- A deny list matches exact names: `github.com` didn't cover
  `www.github.com`. List every alias, or allow-list instead.

## Tests that test something
- **Break the code and watch the test fail.** Before merging, comment out
  or invert the line the test is about; if the test still passes, it tests
  nothing. Say in the PR that you did this. Seen: a hold-to-repeat test
  that passed with the rule removed; a draw test that counted HUD pixels.
- **A probe must fail when the thing is missing.** If the fallback
  happens anyway on the test machine, check the attempt, not the end
  state. Seen: "stays on the CPU" passed with no GPU to move to.
- A test that writes to a child process must allow it to exit first.
- **Feed tests the real format.** Made-up rows hid a reader that crashed
  on every real result file. Use a real file or one written by the code.
- **Fixing a false positive, loosen only past it.** Measure the honest
  maximum, set the rule just above it, and add a planted cheat that must
  still fail.

## Caches and skip-if-done
- **A cache key holds every input to the result.** Seen: a passport
  reused after its pull request moved to another base (keyed on head
  only); a stat cache trusting size and time that `cp -p` sets back.
- **Keep what lets the next run skip work.** A mirror that fetched by id
  and kept no refs re-downloaded all history on every push.

## More
Number, text, shell, thread edges: [defect-edges.md](defect-edges.md).
Coverage, warnings, PR claims: [defect-follow-through.md](defect-follow-through.md).

## Open decisions
- Whether a second session reviews security PRs before merge in every
  repo, not only SourceControl. Default: no; the author's own review
  ([review-before-merge.md](review-before-merge.md)) covers them.
