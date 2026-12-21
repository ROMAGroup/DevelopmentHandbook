# Git workflow

ROMA hosts code on GitHub under [ROMAGroup](https://github.com/ROMAGroup).
ROMA is building its own version control system
([SourceControl](https://github.com/ROMAGroup/SourceControl)); this page covers
Git until that replaces it.

## Branches
- `main` is the default branch and always builds. Change it only through pull
  requests. Never push to it directly and never force-push it.
- One task, one short-lived branch, from current `main`. Never two people or
  agents on one branch.
- Before starting, check open PRs and branches so you don't duplicate
  someone's work. If one already covers your task, build on it or close it
  with a note saying what replaced it.
- Never rewrite history on a branch someone else is working on.
- Keep a PR under 300 changed lines where the work allows (lock files,
  `results/`, `reviews/` and pictures don't count), each building and
  passing on its own: small ones hide fewer defects from the review
  ([review-before-merge.md](review-before-merge.md)).

## Commits
- Summary line in the imperative ("Add jump buffering"), under about 70
  characters, a blank line, then why, if not obvious.
- Commit small, working steps. Each commit should build.
- Agents end every commit message with
  `Claude-Session: https://claude.ai/code/<session id>`
  ([review-before-merge.md](review-before-merge.md)).
- Never commit secrets, build output (`target/`, `node_modules/`, `dist/`),
  editor files, local machine paths or large generated files. Every repo
  has a `.gitignore`.

## Merging
- PRs are always squash-merged, so `main` gets one commit per PR. Never a
  merge commit or rebase merge. Procedure:
  [code-review.md](code-review.md#merging).
- After a PR merges, delete its branch, on GitHub and locally. `main` is the
  only long-lived branch. Every ROMA repo should have GitHub's
  "Automatically delete head branches" setting on; until it is, whoever
  merges deletes the branch by hand.

## Branch hygiene
- Make as few branches as you can: cloud sessions can push but may not
  delete a branch, so every extra branch can outlive its use. One branch
  per task, reused for that task's follow-ups; once its PR merges, restart
  it from the current `main` before the next follow-up.
- Reviewers never push a branch of failing tests. The tests go in the
  `notes` of their changes-requested record in AgentEvals
  ([review-before-merge.md](review-before-merge.md)); the fix's author
  copies them from there into the fix PR so they land in `main`, in a
  commit under the author's own session id. Never cherry-pick another
  session's commit: its `Claude-Session:` line makes that session a
  co-author, whose pass then isn't independent (SourceControl #68).
- Delete your own branch once it merges or is abandoned, where your
  session can; where it can't, the repo's "Automatically delete head
  branches" setting does. The first improvement run of each day runs the
  tool below on every repo and lists `in-main` branches in its report;
  the studio lead deletes them.
- `python3 tools/branch_hygiene.py --git <clone> --repo <owner/repo>`
  says, for each branch with no open PR, whether `main` holds its commits
  (merged, cherry-picked or squash-merged). Only `in-main` is safe to
  delete; for the rest, carry the change over or confirm `main` does the
  same another way first.

## Cloud and local copies
- Pull before you start, in the cloud or locally; never work from a stale
  copy. The repo is the only hand-off between machines
  ([where-work-runs.md](where-work-runs.md)).

## Open decisions
- Branch naming. Default: `<name>/<short-task>`; agent tools may use their
  own prefix (for example `claude/...`).
- Protect `main` on GitHub (require PR and passing checks). Default: yes.
- Where large binary assets live (Git LFS, SourceControl, or elsewhere).
  See [areas/game.md](../areas/game.md).
