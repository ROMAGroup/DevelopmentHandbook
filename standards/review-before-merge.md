# Review before merge

Large PRs merge only after an independent AI reviewer passes them; small
PRs self-merge as before. All review is done by AI agents: no human review
and no GitHub approval is ever required (studio lead, 2026-12-12).

## Why
Review of 28 merged PRs found a defect in 15: 12 of 17 at 300+ changed
lines, 3 of 11 under. CI caught almost none.

## The rule
- A PR is **large** at 300 or more changed lines, not counting lock files,
  `results/`, `reviews/` and pictures (`tools/review_gate.py`), or if it
  changes deploy files ([deploys.md](deploys.md)).
- A large PR merges only when the `review-gate` status is green: a reviewer
  session that is not the PR's author has written a `pass` record for its
  head commit. Merging `main` in afterwards keeps the pass: the gate replays
  the reviewed head merged with that `main` and needs the same tree. Any
  other new commit, an edit inside a merge, or a conflict resolution needs
  another pass. `changes-requested` turns it red.
- Never write an approval for your own PR, and never merge around the gate.
- Authors and reviewers end every commit and PR description with
  `Claude-Session: https://claude.ai/code/<session id>`: the gate tells
  them apart.
- The gate's job turning green is not a pass: the `review-gate` status is.
  Branch protection requires it, with every other check and an up-to-date
  branch, so auto-merge (code-review.md, Merging) waits for it.
  `python3 tools/merge_pr.py --repo <r> --pr <n>` checks the same by hand.
- Every ROMA repo runs `.github/workflows/review-gate.yml`
  ([template](../templates/workflows/review-gate.yml)).

## Keep PRs small
- Split work into PRs under 300 lines that each build and pass on their
  own: data model, then logic, then UI, then docs. Small PRs skip the queue
  and had a quarter of the defect rate.
- Never split so that `main` breaks between PRs, or to dodge the gate.
- Waiting on review? Start the next task.

## For the reviewer
- Queue: `python3 tools/review_gate.py waiting --repos <list>`.
- Starting a review (studio lead, 2026-12-16): after opening or pushing
  to a PR whose gate is pending, the author fires the "ROMA review now"
  routine with the PR link.
- Approval: one file in AgentEvals
  `reviews/approvals/<owner>-<repo>-<pr>-<sha12>.json`, lower case:
  `{"schema": "roma.review-approval/1", "repo", "pr", "head_sha",
  "reviewer", "reviewed_at", "result": "pass" | "changes-requested",
  "notes"}`. Merge it through a small AgentEvals PR. The gate picks it up
  within 15 minutes, or at once if the author re-runs `review-gate`.
- Defects you find in merged PRs: the ledger format in
  [code-review.md](code-review.md#independent-review-after-merge).
- Re-review: first run the failing tests from every earlier
  changes-requested record on the PR; they must pass before you pass. A
  head that only merges `main` keeps the last verdict (SourceControl #36
  merged a known defect otherwise).
- Failing tests go in your record's `notes`, never on a branch: a fenced
  block per file, path on its opening line (` ```rust tests/review.rs`).
  Your PR comment names the record; the author copies tests from it.
- Sabotage runs, every review (studio lead, 2026-12-12): break each fix
  and key new line in turn, confirm a test fails, restore it. A break no
  test catches is a finding. Your own tests must fail on the head and pass
  with a minimal fix applied locally. List each run in the notes as
  `change -> failing test`.

## Limits
- All agents commit as one GitHub account, so GitHub can't tell reviewer
  from author. The gate checks session ids: it stops mistakes, not
  cheats. The fix is planned in [agent-identities.md](agent-identities.md): a pass becomes a GitHub
  review by the reviewer's App.
- When git can't replay the merge, the gate compares the PR's own lines
  hunk by hunk; a merge that moves a line within its hunk is not seen.

## Open decisions
- Threshold: 300 lines. Default: revisit when 50 more PRs are reviewed.
