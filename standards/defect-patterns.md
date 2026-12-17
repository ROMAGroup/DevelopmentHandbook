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
- **Normalise, then match.** Turn the input into one standard form first
  (expand every `{a,b}` alternative, drop spaces and line breaks the
  language ignores, resolve absolute paths and `..`), then check it. Seen:
  `{./secret,./keys}` passed a glob check; `#[ ignore ]` and a multi-line
  `cfg_attr` hid a test; an absolute path read a private file as public.
- Prefer parsing (YAML, `git -z`, structured APIs) to regexes on raw text.
- A deny list matches exact names: `github.com` didn't cover
  `www.github.com`. List every alias, or allow-list instead.

## Tests that test something
- **Break the code and watch the test fail.** Before merging, comment out
  or invert the line the test is about; if the test still passes, it tests
  nothing. Say in the PR that you did this. Seen: a hold-to-repeat test
  that passed with the rule removed; a draw test that counted HUD pixels.
- A test that writes to a child process must allow it to exit first.
- **Feed tests the real format.** Made-up rows hid a reader that crashed
  on every real result file. Use a real file or one written by the code.
- **Fixing a false positive, loosen only past it.** Measure the honest
  maximum, set the rule just above it, and add a planted cheat that must
  still fail.

## Edges
- Floats: never require an exact `==` after snapping; compare with a
  tolerance or snap in integer space.
- Unicode names: compare with full case folding, not `to_lowercase`
  (`ς`/`σ`, `ſ`/`s`, `µ`/`μ`). Byte length is not character count.
- Shell: a step that pipes (`cmd | tee`) needs `set -o pipefail`
  (`shell: bash` in GitHub Actions), or a crash goes green.
- Ranges: a negative size or empty range must be a no-op, not a panic.
- Isolation: code that runs real tools (probes, evals) clears the user's
  settings for them (`SC_VAULT_*`), or it writes into their real data.
- Threads: a barrier or join without a timeout hangs the run when one
  worker fails first.
- Order: timestamps tie; break ties with an id that only grows.

## Open decisions
- Whether a second session reviews security PRs before merge in every
  repo, not only SourceControl. Default: no; independent review after
  merge records defects in the ledger.
