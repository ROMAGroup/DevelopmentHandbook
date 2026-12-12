# Code review

## Opening a PR
- One task per PR, in one repo. Keep it small enough to review in one sitting.
- Use the [PR template](../templates/pull_request_template.md): what changed,
  why, how it was tested (with output), what it affects, open questions.
- List open questions instead of guessing.
- A PR with failing checks is not ready for review. Open it as a draft.
- If the PR affects another repo, write `Affects: <Repo>` and follow
  [About/working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md).
- Say if an AI agent wrote it, and which one.

## Reviewing
Check in this order:
1. Does it do what the PR says, and is it needed by a listed priority?
2. Correctness: edge cases, errors, the tests.
3. Security: secrets, unsafe input handling, new dependencies.
4. The rules in this handbook and the repo's `AGENTS.md`.
5. Style, last. Formatters and linters handle most of it.

- Ask for a test when behavior changed without one.
- Mark optional suggestions "nit:" so the author knows they can skip them.
- Review agent-written code as carefully as human code. Check that tests
  actually exercise the change and were not weakened.

## Merging
Agents merge their own PRs once checks are green. Never ask Pranav for
confirmation and never wait for a human review (About's
[AGENTS.md](https://github.com/ROMAGroup/About/blob/main/AGENTS.md), Pranav,
2026-12-12). The agent is its own reviewer: go through "Reviewing" above on
its own diff. Then:
1. Fetch the latest `main`. Review the branch's changes and what changed on
   `main` since the branch started.
2. Resolve conflicts by merging `main` into the branch (never rebase or
   force-push a shared branch). Fix anything that breaks when the two are
   combined. Re-run the checks.
3. Merge only when checks are green, conversations are resolved and there is
   no conflict.
4. Always use **Squash and merge**. Never a merge commit, never rebase and
   merge.
5. Delete the branch, on GitHub and locally.

## Decided by Pranav
- Approvals needed before merging: none. The author agent self-reviews and
  merges (2026-12-12).
