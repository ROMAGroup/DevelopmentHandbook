# Git

ROMA's code is on GitHub until
[SourceControl](https://github.com/ROMAGroup/SourceControl) replaces it.

- `main` always builds and changes only through pull requests, squash-merged:
  one commit per PR. Never push to it or force-push it.
- Never rewrite history on a branch someone else uses, and never put two
  agents on one branch.
- Commit messages: what changes, in the imperative, then why if it isn't
  obvious, then `Claude-Session: https://claude.ai/code/<session id>`.
- An open PR already covers your task? Build on it, or close it with a note.
- Never commit build output, editor files or large generated files.

## Branches
- Make few. Cloud sessions can push but often not delete, so each extra
  branch can outlive its use. Use one per task, and restart it from the current
  `main` for a follow-up.
- `main` is the only long-lived branch. A merge deletes its branch, through
  `merge_pr.py` or the repo's "Automatically delete head branches" setting.
  Delete one you abandon, or list it for the studio lead.
- Failing tests from a review go in the review record's `notes`, and the
  author commits them under their own session. Cherry-picking a reviewer's
  commit makes that session a co-author, and its pass no longer independent.

## Branch hygiene
`python3 tools/branch_hygiene.py --git <clone> --repo <owner/repo>` says, for
each branch with no open PR, whether `main` holds its commits. Only `in-main`
is safe to delete. For the rest, carry the change over or show that `main` does
the same another way. The first improvement run of a day runs it on every repo
and lists what the studio lead can delete.

## Open decisions
- Branch names. Default: `<name>/<short-task>`; agent tools use their own
  prefix.
- Where large binary assets live. See [game-assets.md](../areas/game-assets.md).
