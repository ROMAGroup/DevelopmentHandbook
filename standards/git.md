# Git workflow

ROMA hosts code on GitHub under [ROMAGroup](https://github.com/ROMAGroup).
ROMA is building its own version control system
([SourceControl](https://github.com/ROMAGroup/SourceControl)); this page covers
Git until that replaces it.

- `main` is the default branch and always builds. Change it only through pull
  requests.
- One task, one short-lived branch. Never two people or agents on one branch.
- Before starting, check open PRs so you don't duplicate someone's work.
- Commit messages: a short summary line in the imperative ("Add jump
  buffering"), a blank line, then why, if not obvious.
- Commit small, working steps. Each commit should build.
- PRs are always squash-merged, so `main` gets one commit per PR. Never a
  merge commit or rebase merge. Procedure:
  [code-review.md](code-review.md#merging).
- After a PR merges, delete its branch, on GitHub and locally. `main` is the
  only long-lived branch. Every ROMA repo should have GitHub's "Automatically
  delete head branches" setting on, which does the GitHub side; until it is
  on, whoever merges deletes the branch by hand.
- Never rewrite history on a branch someone else is working on, and never
  force-push `main`.
- Never commit secrets, build output (`target/`, `node_modules/`), editor
  files or large generated files. Every repo has a `.gitignore`.

## Decided by Pranav
- TODO(Pranav): branch naming. Default: `<name>/<short-task>`; agent tools may
  use their own prefix.
- TODO(Pranav): protect `main` on GitHub (require PR and passing checks).
  Default: yes.
- TODO(Pranav): where large binary assets live (Git LFS, SourceControl, or
  elsewhere). See [areas/game.md](../areas/game.md).
