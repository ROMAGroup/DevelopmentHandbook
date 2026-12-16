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
- Keep a PR under 300 changed lines where the work allows; larger ones wait
  for the independent reviewer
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
