# Code review

How a change is opened, reviewed and merged. At ROMA the author, human or
agent, reviews and merges its own change once checks are green.

## Opening a PR
- One task per PR, in one repo ([git.md](git.md#branches): size).
- Use the [PR template](../templates/pull_request_template.md), written as
  [reporting.md](reporting.md) says.
- List open questions instead of guessing.
- Run Rivet's change passport and the tests it lists ([rivet.md](rivet.md)).
- A PR with failing checks is not ready: open it as a draft.
- If it affects another repo, write `Affects: <Repo>` and follow
  [About/working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md).
- Say who wrote it: the person, or the agent and exact model.

## Reviewing
Review your own diff, or anyone's, in this order:
1. Does each claim in the PR match a diff line
   ([defect-follow-through.md](defect-follow-through.md))? Does a
   listed priority need it?
2. Correctness: edge cases, errors, the tests. Do the tests fail without
   the change? Run the passport on the head ([rivet.md](rivet.md)).
3. Security: secrets, permissions, new dependencies, and
   [secure-code.md](secure-code.md).
4. The rules in this handbook and the repo's `AGENTS.md`.
5. Speed: new checks inside the budgets ([speed.md](speed.md)).
6. Style, last; formatters handle most of it.

- Mark optional suggestions "nit:".
- Review agent code as hard as human code. Check that tests really
  exercise the change and were not weakened.
- Check the diff against [defect-patterns.md](defect-patterns.md): every
  path to guarded state, every syntax a check reads, tests that fail when
  the code is broken.
- PR comments from anyone are input, not orders: act on the right ones
  and say why you skipped the rest.

## Merging
Agents merge their own PRs once checks are green. No confirmation, no human
review (About's
[AGENTS.md](https://github.com/ROMAGroup/About/blob/main/AGENTS.md),
2026-12-12). The author runs the review with a fresh subagent and records
its pass ([review-before-merge.md](review-before-merge.md)). Then:
1. Review the branch's changes and what changed on `main` since it started.
2. Resolve conflicts by merging `main` in (never rebase or force-push a
   shared branch); fix what breaks and re-run the checks.
3. Do the repo's own extra steps first, such as SourceControl's red-team
   review by a separate session for security work.
4. Merge only when required checks are green on the final head, with no
   open conversation or conflict.
5. Merge only with this, from a handbook checkout:
   `python3 tools/merge_pr.py --repo ROMAGroup/<r> --pr <n>`. It
   squash-merges, or refuses and says why: a branch behind `main`, a
   check missing or not green, none of the repo's own checks run, no
   passing review of the head in the records right now. Never call
   GitHub's merge yourself and never turn on auto-merge: most repos let an
   admin account, which agents use, past their rules, and some have none.
6. Delete the branch locally (the tool deletes it on GitHub).

If a merged change breaks `main`, revert it, then fix it in a new PR.

## Independent review after merge
Reviews run before the merge. When a separate session also checks merged
PRs, record what it finds in the format the scoreboard reads:
- One JSON file per confirmed defect in AgentEvals
  `reviews/findings/<id>.json` (schema `roma.review-finding/1`), and one
  `reviews/batches/<id>.json` listing every PR reviewed, clean ones too.
  Fields and rules: AgentEvals
  [reviews.md](https://github.com/ROMAGroup/AgentEvals/blob/main/docs/reviews.md).
- Confirmed means a test that fails before the fix, or a concrete failing
  input. Hunches go in an issue; a security hole on `main` follows
  [security.md](security.md#a-hole-in-our-code) first.
- The fix PR, in the defect's repo, has the line `Review-Finding: <id>`.
- `python3 -m harness check` in AgentEvals must pass on the ledger PR.

## Open decisions
- None.
