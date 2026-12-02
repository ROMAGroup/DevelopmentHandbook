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
- AI agents never merge.
- Resolve every conversation and get green checks before merging.

## Decided by Pranav
- TODO(Pranav): who may approve and merge. Default: Pranav.
- TODO(Pranav): approvals needed. Default: one, not the author.
- TODO(Pranav): merge method. See [git.md](git.md).
