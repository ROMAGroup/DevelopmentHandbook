# Git workflow

ROMA hosts code on GitHub under [ROMAGroup](https://github.com/ROMAGroup).
ROMA is also building its own version control system
([SourceControl](https://github.com/ROMAGroup/SourceControl)); this page covers
Git until that replaces it.

- `main` is the default branch. Do not push directly to it; change it through
  pull requests.
- Work on a short-lived branch per change.
- Commit messages: a short summary line in the imperative ("Add jump
  buffering"), then a body explaining why if it is not obvious.
- Never rewrite history on a branch someone else is working on.
- Never commit secrets, large generated files or build output (`target/`).

## Not decided yet
- TODO(Pranav): branch naming convention.
- TODO(Pranav): merge strategy (squash, rebase or merge commits).
- TODO(Pranav): how large binary assets (art, audio) are stored: Git LFS,
  SourceControl, or elsewhere.
