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
2. **Have it reviewed.** Start a subagent with fresh context. Give it the PR
   link, [code-review.md](code-review.md) and any earlier records, not your
   reasoning. It reports and never edits your branch.
3. **Fix what it finds**, push, and have the new head reviewed: earlier
   failing tests first, then what changed. Drop a finding only with evidence,
   in the notes.
4. **Record the verdict** (below) and start the gate on the PR's repo:
   `gh api -X POST repos/ROMAGroup/<r>/actions/workflows/review-gate.yml/dispatches -f ref=main`
   (the handbook's own is `gate.yml`).
5. **Merge**, once every open comment is acted on or answered, from a handbook
   checkout:
   `python3 tools/merge_pr.py --repo ROMAGroup/<r> --pr <n>`. It
   squash-merges and deletes the branch, or says which rule fails. If the
   branch is behind, merge `main` in; if there is a conflict, resolve it that
   way too, never with a rebase of a shared branch.

Merge no other way, auto-merge and GitHub's own button included: agents use an
admin account that GitHub lets past some repos' rules. If `main` breaks after
your merge, revert, then fix it in a new PR; nothing else merges while it is
red.

Can't start a subagent, or your one AgentEvals branch holds the PR itself, so
the record has no branch to go on? Ask another session for the review.

## The record
One file in AgentEvals `reviews/approvals/`, by its own PR there, which you
merge: a PR that only adds files under `reviews/` is the review and needs none.
`merge_pr.py` brings such a PR up to date itself and waits for its checks.
Name: `<owner>-<repo>-<pr>-<sha12>-same-session.json`, lower case; another
session's review leaves out `-same-session`.
`{"schema": "roma.review-approval/1", "repo", "pr", "head_sha",
"reviewer", "reviewed_at", "result": "pass" | "changes-requested",
"notes", "review_kind": "same-session"}`
- `pr` is a number, `head_sha` all 40 characters, or the gate ignores the file.
- `reviewer` is the session id. `review_kind` is `same-session` when that
  session wrote any of the PR, and absent otherwise. Never call your own
  review independent.
- `notes`: what was run and found in every round, each sabotage as
  `change -> failing test`. A hole still open on `main` in something running
  stays out until its fix is live ([security.md](security.md#a-hole-in-our-code)).

## What the gate counts
- A pass on the current head. Merging `main` in keeps it (the gate replays
  the merge); any other commit, a conflict fix too, needs a new one.
- Your own pass never clears another session's `changes-requested`. That
  lapses only when your changed lines differ: push the fix.
- The `review-gate` status, not its job turning green.
- Dependabot's PRs need no session line.

Session ids are self-reported, so the gate stops mistakes, not cheats. A
separate reviewer account would show who reviewed, but it can't go with
authors running their own review, so that plan was dropped (studio lead,
2026-12-22).
