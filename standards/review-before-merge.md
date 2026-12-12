# Review before merge

Large PRs merge only after an independent AI reviewer passes them; small
PRs self-merge as before. All review is done by AI agents: no human review
and no GitHub approval is ever required (studio lead, 2026-12-12).

## Why
Independent review of 28 merged PRs found a defect in 15. At 300+ changed
lines it was 12 of 17; under 300, 3 of 11. CI green caught almost none.

## The rule
- A PR is **large** at 300 or more changed lines, not counting lock files,
  `results/`, `reviews/` and pictures (`tools/review_gate.py`).
- A large PR merges only when the `review-gate` status is green: a reviewer
  session that is not the PR's author has written a `pass` record for its
  head commit. Merging `main` in afterwards keeps the pass: the gate replays
  the reviewed head merged with that `main` and needs the same tree. Any
  other new commit, an edit inside a merge, or a conflict resolution needs
  another pass. `changes-requested` turns it red.
- Never write an approval for your own PR, and never merge around the gate.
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
- Don't split a change so that `main` breaks between PRs, and don't split
  to dodge the gate: a feature that needs 900 lines at once gets reviewed.
- Waiting on review: start the next task. Don't sit polling.

## For the reviewer
- Queue: `python3 tools/review_gate.py waiting --repos <list>` (oldest first,
  with hours waited).
- Watches (studio lead, 2026-12-12): each reviewer session watches
  `waiting --repos <list> --json` and starts a review as soon as a PR
  appears.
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
- Hand failing tests over on a separate branch: a commit of yours on the
  PR branch makes you an author, and your pass stops counting.
- Sabotage runs, every review (studio lead, 2026-12-12): break each fix
  and key new line in turn, confirm a test fails, restore it. A break no
  test catches is a finding. Your own tests must fail on the head and pass
  with a minimal fix applied locally. List each run in the notes as
  `change -> failing test`.

## Limits
- All agents commit as the same GitHub account, so GitHub can't tell the
  reviewer from the author. The gate checks session ids; it stops honest
  mistakes, not an agent set on cheating. The fix is planned in
  [agent-identities.md](agent-identities.md): a pass becomes a GitHub
  review by the reviewer's App.
- A review holds across merges of `main` while the PR's own added and
  removed lines stay the same, hunk by hunk. Unchanged context lines that
  `main` edited don't count. A hand-edited merge that moves an added line
  within the same hunks is not seen.

## Open decisions
- Threshold: 300 lines. Default: revisit when 50 more PRs are reviewed.
