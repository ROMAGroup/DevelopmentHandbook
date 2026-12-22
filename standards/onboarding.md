# Starting a session

What an agent does at the start of any ROMA task, before changing anything.
(People have their own version: the human section, which agents keep
current but never read for guidance.)

## Load context, in this order
1. About's [AGENTS.md](https://github.com/ROMAGroup/About/blob/main/AGENTS.md):
   priorities and hard rules.
2. This handbook's [AGENTS.md](../AGENTS.md): the rules for every repo and
   the task table.
3. Only the pages the task table names for your task.
4. The target repo's `AGENTS.md`, then the files you will touch.
Stop there. Load a further page only when the task reaches it. Under the
improvement directive, also re-read its page and log after any compaction.

## Check the ground
- Fetch the latest `main`. Check open PRs and branches so you don't
  duplicate or collide with another session's work; if one overlaps, work
  around its files or ask.
- Run the repo's check command once on the clean checkout. If it fails,
  that is the first problem to report.
- Secrets never come with a clone. Use the repo's fake sample data; ask the
  studio lead if a task truly needs a real credential.
- Decide where the work runs: cloud unless a step needs a real machine or
  the studio lead's Chrome ([where-work-runs.md](where-work-runs.md)).

## Do the task
1. Confirm a listed priority needs it. If not, ask before starting.
2. Branch from current `main` ([git.md](git.md)).
3. Make the smallest change that does the job, with a test
   ([testing.md](testing.md)).
4. Run the checks and keep their output.
5. Open a PR from the [template](../templates/pull_request_template.md),
   written as [reporting.md](reporting.md) says.
6. Run its review, squash-merge, delete the branch
   ([code-review.md](code-review.md#merging)).
7. If the change alters what people need to know, update the human
   section in the same PR (see AGENTS.md, "Human section").

## When stuck
- Search the handbook and About first; the answer is usually written down.
- If a rule is unclear or wrong, say so in the PR and keep working on what
  does not depend on it ([decisions.md](decisions.md)).
- Never guess at a decision someone else owns.
- Before the session ends, push. Work left only in a container is lost.
