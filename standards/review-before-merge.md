# Review before merge

Every PR, any size, merges only after a recorded review passes its head.
The agent that wrote it runs that review itself, with a subagent that
starts fresh, then squash-merges (studio lead, 2026-12-21). No human
review (2026-12-12).

## Why
Review found a defect in 15 of 28 merged PRs, and sent 7 of the 8 Rivet
PRs from #28 to #35 back at least once. CI caught almost none. So the review
stays; only the wait for another session went.

## The author's loop
1. Push the PR. Every commit and the description end with
   `Claude-Session: https://claude.ai/code/<session id>`; no line, no merge.
2. Start a subagent with fresh context. Give it the PR link, this page and
   any earlier records, never your reasoning or what you think is fine.
   It reports; it never edits your branch.
3. Fix what it finds, push, and review the new head: earlier failing tests
   first, then what changed. Repeat until it passes. Drop a finding only
   with evidence, in the notes.
4. Record the verdict (below), start `review-gate` on the PR's repo:
   `gh api -X POST repos/<r>/actions/workflows/review-gate.yml/dispatches -f ref=main`
   (the handbook's is `gate.yml`), and merge with `tools/merge_pr.py`,
   the only way to merge ([code-review.md](code-review.md#merging)).

No subagents in your session, or no second branch you may push for the
record while your AgentEvals branch holds the PR itself? Ask another
session for the review.

## For the reviewer
- Try to break the change. Read the diff in the order of
  [code-review.md](code-review.md#reviewing) and run the tests.
- Sabotage runs, every review (studio lead, 2026-12-12): break each fix
  and key new line in turn, confirm a test fails, restore it. A break no
  test catches is a finding.
- A finding needs a failing test or a concrete input. Its test goes in the
  notes as a fenced block with its path; the author adds it to the PR.

## The record
One file in AgentEvals `reviews/approvals/`, named
`<owner>-<repo>-<pr>-<sha12>-same-session.json`, lower case (another
session's review: without `-same-session`):
`{"schema": "roma.review-approval/1", "repo", "pr", "head_sha",
"reviewer", "reviewed_at", "result": "pass" | "changes-requested",
"notes", "review_kind": "same-session"}`.
- `reviewer` is the session id. `review_kind` is `same-session` when that
  session wrote any of the PR; leave it out otherwise. Never call your own
  review independent.
- Notes: what the reviewer ran and found, each sabotage as
  `change -> failing test`, and every round's findings.
- A hole still open on `main` in something running stays out of the notes
  until its fix is live ([security.md](security.md#a-hole-in-our-code)).
- It goes in by its own AgentEvals PR, which you merge. A PR that only adds
  files under `reviews/` is the review itself and needs none.

## What the gate holds you to
- Green needs a pass on the current head. Merging `main` in keeps it (the
  gate replays the merge); any other commit or a conflict fix needs another.
- Your own pass counts only when marked, and never clears another
  session's `changes-requested`: that lapses once your changed lines are
  shown to differ, not by an amend, a rebase or a merge. Push the fix.
- A bot's PR (Dependabot) needs no session line; a clean merge of `main`
  into it adds no author.
- The `review-gate` status counts, not its job turning green. GitHub may
  not stop you merging around it; `tools/merge_pr.py` does.

## Limits
- Session ids and the mark are self-reported: the gate stops mistakes, not
  cheats. [agent-identities.md](agent-identities.md) plans accounts.
- With no clone, the gate compares patches: a line moved in its hunk by a
  merge is not seen.

## Open decisions
- None.
