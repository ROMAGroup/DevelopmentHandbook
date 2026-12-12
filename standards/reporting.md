# Reporting work

How to tell the team what you did: PR descriptions, status updates and
results. Same rules for people and agents.

## Lead with the result
- First line: what happened. "Merged: landing is 30x faster" beats a story
  of how you got there.
- Then what it depends on, what is left and anything someone must do.
  Nothing else.
- Short, plain sentences. Be blunt: say "this is wrong" or "this failed"
  when it is.

## Evidence, not claims
- Every claim that something works comes with the command and the last
  lines of its output, a link, or a screenshot.
- Numbers come with how they were measured: machine, build (debug or
  release), trial count and spread. One run is not a result.
- Before and after numbers are measured at the same time on the same
  machine ([speed.md](speed.md#measuring)).
- If you guessed, say it was a guess. "Not tested" and "not measured" are
  better than a confident guess.

## Say what went wrong
- Report failures, crashes, abandoned attempts and regressions as plainly
  as successes. Hiding a bad run makes every other number useless.
- Name what you did not do and why (blocked, out of scope, no access).
- If you hit a conflict between rules, say which and what you followed.

## Agent time and cost
- An agent's PR body ends with `Agent-Time: <n> min`, from the task's start
  to the PR opening, waits included, and `Agent-Tokens: <n>` when its tool
  shows the count. Write `unknown` rather than guess.
- AgentEvals' scoreboard reads these lines to find what makes tasks slow.

## Where reports go
| What | Where |
|------|-------|
| A change | Its PR, from the [template](../templates/pull_request_template.md). |
| A bug or a task for later | An issue in the repo that owns it. |
| A cycle under the improvement directive | The [improvement log](../improvement/log.md). |
| Design reasoning | The repo's `docs/design.md`. |
| A studio-wide decision | About's [decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md). |

- Don't send status updates that need nothing from anyone; put progress in
  the PR or log and report when there is a result, a blocker or a question.
- A blocker opens with the exact ask: what you need, from whom.
- Never paste secrets, real studio data or a local machine's private paths
  into a report.
