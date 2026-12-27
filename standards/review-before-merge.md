# From pull request to merge

Every PR, any size, merges only after a recorded review passes its current
head. The agent that wrote the change runs that review with a fresh subagent
and merges it; no human review (studio lead, 2026-12-12 and 2026-12-21).
The reason: reviews found a defect in over half of the merged PRs they looked
at, written by capable models with green CI.

## The author
1. **Open it** from the [template](../templates/pull_request_template.md),
   small enough to review in one sitting, under about 300 changed lines where
   the work allows. Say what a reader would notice, how it was tested, what
   wasn't, and `Affects: <Repo>` if another repo is touched. Put
   `Claude-Session: https://claude.ai/code/<session id>` in the description
   and every commit; without it nothing merges.
2. **Have it reviewed.** Start a subagent with fresh context, not a session
   that has done other work: each step re-reads all of it. Give it the PR
   link, [code-review.md](code-review.md) and any earlier records, not your
   reasoning. It reports and never edits your branch.
3. **Fix what blocks**, push, and have the new head reviewed: earlier failing
   tests first, then only what `review_record.py delta` shows. Drop a finding
   only with evidence, in the notes.
4. **Record and merge** in one command, from a handbook checkout, once every
   open comment is acted on or answered:
   `python3 tools/merge_pr.py --repo ROMAGroup/<r> --pr <n> --record <file>`.
   It checks the record, merges it into AgentEvals, starts the gate, and
   squash-merges the PR, or says which rule fails. Run again, it goes on where
   it stopped. If the branch is behind, merge `main` in; that keeps the pass.
   A conflict is resolved that way too, never with a rebase of a shared branch.

Merge no other way, auto-merge and GitHub's own button included: agents use an
admin account that GitHub lets past some repos' rules. If `main` breaks after
your merge, revert, then fix it in a new PR; nothing else merges while it is
red.

Can't start a subagent, or your one AgentEvals branch holds the PR itself, so
the record has no branch to go on? Ask another session for the review.

## The record
A file in AgentEvals `reviews/approvals/`. `tools/review_record.py` makes it:
- `new --repo ROMAGroup/<r> --pr <n>` fills in the head, its CI runs and their
  test counts; `--same-session` when your session wrote any of the PR. Never
  call your own review independent.
- `run --file <file> -- <command>` runs a command, adds what came of it and
  shows you what will be public.
- `sabotage --file <file> --plan <breaks.json> -- <command>` tries each break of
  a list on copies of the head and adds `break -> test that caught it` to the
  notes; the same test has to fail twice. `--jobs` tries several at once, but
  leave it out where a test looks at all programs of the machine. A
  `CARGO_TARGET_DIR` of its own, kept between reviews, saves most of the build.
- By hand: `result` (`pass` or `changes-requested`), the findings, what was
  `not_checked`, and `notes`: what each round found. A hole still open on
  `main` in something running stays out until its fix is live
  ([security.md](security.md#a-hole-in-our-code)).
- `check <file>` compares every claim with GitHub: runs, counts, places,
  quotes. A record that fails it isn't merged. From 2026-12-28 every record
  needs its `evidence`.

## What the gate counts
- A pass on the current head. Merging `main` in keeps it (the gate replays
  the merge), so record as soon as the review is done; any other commit, a
  conflict fix too, needs a new one.
- Your own pass never clears another session's `changes-requested`. That
  lapses only when your changed lines differ: push the fix.
- The `review-gate` status, not its job turning green.
- Dependabot's PRs need no session line.

Session ids are self-reported, so the gate stops mistakes, not cheats. A
separate reviewer account would show who reviewed, but it can't go with
authors running their own review, so that plan was dropped (studio lead,
2026-12-22).
