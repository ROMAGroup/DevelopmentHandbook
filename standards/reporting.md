# Reporting

For pull requests, status updates and results.

- Lead with what happened: "Merged: landing is 30x faster". Then what is left
  and what someone has to do. If you are blocked, open with what you need and
  from whom.
- Evidence comes with each claim: the command and the last lines of its
  output, a link or a picture. Numbers say how they were measured (machine,
  build, how many runs, spread), before and after at the same time.
- Report failures, regressions and abandoned attempts as plainly as successes,
  and what you didn't do. "Not tested" and "this is a guess" are fine.
- Send a message for a result, a blocker or a question. Progress goes in the PR
  or the log.

An agent's PR ends with `Agent-Time: <n> min`, from the task's start to the PR,
and `Agent-Tokens: <n>`, or `unknown`. AgentEvals' scoreboard reads them to
find what makes tasks slow.

| What | Where |
|------|-------|
| A bug or a task for later | An issue in the repo that owns it; never a security hole ([security.md](security.md#a-hole-in-our-code)) |
| An improvement cycle | The [improvement log](../improvement/log.md) |
| Why something is built the way it is | The repo's `docs/design.md` |
| A studio-wide decision | About's [decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md) |
