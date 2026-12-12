# First day

How a new team member, human or agent, gets from nothing to a merged PR.

## Read, in this order
1. About's [AGENTS.md](https://github.com/ROMAGroup/About/blob/main/AGENTS.md):
   what ROMA is, current priorities, hard rules.
2. This handbook's [AGENTS.md](../AGENTS.md), then the pages its table
   sends you to for your task.
3. The repo's own `AGENTS.md` and `README.md`.

Skim the rest of About ([team.md](https://github.com/ROMAGroup/About/blob/main/team.md),
[repos.md](https://github.com/ROMAGroup/About/blob/main/repos.md),
[decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md))
once, so you know where answers live.

## Set up
- A GitHub account with access to [ROMAGroup](https://github.com/ROMAGroup).
- Git, Python 3.11+ and stable Rust (`rustup`, with `rustfmt` and
  `clippy`). Some repos also need Node; their `AGENTS.md` says which version.
- Clone only the repo you are working on. Every repo builds and tests on its
  own (About's
  [working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md)).
- Run the repo's check command from its `AGENTS.md` once before changing
  anything, so you know it passes on a clean checkout. If it doesn't, that
  is your first issue.
- Secrets never come with a clone. Use the repo's fake sample data; ask the
  studio lead if a task truly needs a real credential.

## Your first change
1. Pick a task that serves a listed priority. Check open PRs so you don't
   duplicate someone's work.
2. Branch from current `main` ([git.md](git.md)).
3. Make the smallest change that does the job, with a test
   ([testing.md](testing.md)).
4. Run the repo's checks and keep their output.
5. Open a PR from the [template](../templates/pull_request_template.md)
   and report it as [reporting.md](reporting.md) says.
6. Self-review, squash-merge and delete the branch
   ([code-review.md](code-review.md#merging)).

## When you are stuck
- Search the handbook and About first; the answer is usually written down.
- If a rule is unclear or wrong, say so in your PR and keep working on what
  does not depend on it. Fix the rule in its own PR once the studio lead
  agrees ([decisions.md](decisions.md)).
- Never guess at a decision someone else owns.
