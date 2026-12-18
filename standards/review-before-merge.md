# Review before merge

Every PR, any size, merges only after an independent AI reviewer passes
it. Review is by AI agents only: no human review or GitHub approval
(studio lead, 2026-12-12; all sizes 2026-12-18).

## Why
Review of 28 merged PRs found a defect in 15. CI caught almost none. A
small PR self-merged a regression before its review finished (Driftlight
#21), so small PRs wait too.

## The rule
- A PR merges only when the `review-gate` status is green: a reviewer
  session that is not the PR's author has written a `pass` record for its
  head. No record: pending. Merging `main` in keeps the pass (the gate
  replays it and needs the same tree); any other new commit, merge edit or
  conflict fix needs another. `changes-requested` turns it red.
- Exception: an AgentEvals PR that only adds files under `reviews/` is
  the review itself and needs none. Editing or removing a record does.
- Never write an approval for your own PR, and never merge around the gate.
- Authors and reviewers end every commit and PR description with
  `Claude-Session: https://claude.ai/code/<session id>`: the gate tells
  them apart. No line: pending (a bot-only PR, like Dependabot's, uses
  its accounts).
- The gate's job turning green is not a pass: the `review-gate` status is.
  Branch protection requires it, with every other check and an up-to-date
  branch, so auto-merge (code-review.md, Merging) waits for it.
  `python3 tools/merge_pr.py --repo <r> --pr <n>` checks the same by hand.
- Every ROMA repo runs `.github/workflows/review-gate.yml`
  ([template](../templates/workflows/review-gate.yml)).

## Keep PRs small
- Split work into PRs under 300 lines (lock files, `results/`, `reviews/`
  and pictures don't count) that each build and pass on their own: data
  model, then logic, then UI, then docs. Small PRs review faster.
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
- Size guide: 300 lines. Default: revisit when 50 more PRs are reviewed.
