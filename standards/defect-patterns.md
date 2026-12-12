# Defect patterns

Bugs agents in this org actually shipped, found by independent review
after self-merge, as rules that stop them coming back. Each rule names the
pattern; the review ledger in
[AgentEvals reviews.md](https://github.com/ROMAGroup/AgentEvals/blob/main/docs/reviews.md)
holds every case. Read this before writing a check, a permission rule or
a test.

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

## Checks that read text
- **Test every way to write the same thing.** YAML `on:` has key, list and
  inline forms; a name can be a word, a handle or an email; Git quotes odd
  paths unless you pass `-z`. Write one test per form.
- **Test the near misses too.** A comment that mentions a job is not the
  job; `Revert "Add a thing to the menu"` is not a revert of "Add a thing";
  another repo's `/pull/16` is not this repo's #16.
- Prefer parsing (YAML, `git -z`, structured APIs) to regexes on raw text.

## Tests that test something
- **Break the code and watch the test fail.** Before merging, comment out
  or invert the line the test is about; if the test still passes, it tests
  nothing. Say in the PR that you did this. Seen: a hold-to-repeat test
  that passed with the rule removed; a draw test that counted HUD pixels.
- A test that writes to a child process must allow it to exit first.

## Edges
- Floats: never require an exact `==` after snapping; compare with a
  tolerance or snap in integer space.
- Unicode names: compare with full case folding, not `to_lowercase`
  (`ς`/`σ`, `ſ`/`s`, `µ`/`μ`). Byte length is not character count.
- Shell: a step that pipes (`cmd | tee`) needs `set -o pipefail`
  (`shell: bash` in GitHub Actions), or a crash goes green.
- Ranges: a negative size or empty range must be a no-op, not a panic.

## Open decisions
- Whether a second session reviews security PRs before merge in every
  repo, not only SourceControl. Default: no; independent review after
  merge records defects in the ledger.
