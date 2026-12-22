# Working with agents

Agents (Claude Code, Codex CLI, Gemini CLI) write most of ROMA's code.

## Starting one
- Give it one task, in one repo: what you want, not how.
- Run it with permission prompts off only inside a container, VM or
  throwaway account, never on your everyday account.
- Never give it live passwords or keys.
- Run several at once only on different repos or different files.

## What an agent does by itself
- Reads the handbook's agent pages and the repo's rules.
- Works in the cloud; does local testing on a local machine when the task
  needs one.
- When the studio lead's own task needs a step in a browser (a GitHub
  settings page, for example), does it in the studio lead's Chrome if that
  is connected, without asking who should. It checks the change held and
  reports it. It still needs the studio lead's yes to spend, delete, or
  change access or security settings they didn't name, and never touches
  passwords, codes or keys.
- Runs Rivet's change passport on its change, to see what the change
  touches and which tests to run. If Rivet says it may collide with another
  open change, the merge tool waits for a line saying how that was settled.
- Opens a pull request with its test output, reviews it, squash-merges it
  once checks pass, and deletes the branch.
- Updates Rivet and deploys it, without asking you first.
- Updates these human pages when it changes a rule you need to know.

## What it won't do without the studio lead
Deploy by hand or set up a new service, publish anything, spend money,
contact anyone outside the studio, make a decision marked
`TODO(<owner>)`, or create a new repo.

## Deploys
A service with a deploy pipeline (Rivet) deploys itself when a change
lands on `main` and CI passes: it checks its health and rolls itself back
if something is wrong. You own the switch: set the repository variable
`RIVET_DEPLOY` to `off` and nothing new deploys. You also own its token,
its `production` environment and the first deploy. A change to the database
deploys itself too, after the pipeline has saved a copy of the data. If it
can't, or an old database change was removed or edited, it stops and waits
for you. If the new version is unhealthy
after a database change, it fails loudly and names the saved copy; putting
that back is your call. Agents may restart a deploy that hit a passing
error, never override one that refused.

## Reviewing what agents did
- Read the pull request's "How it was tested". No output means not proven.
- Check the tests really test the change, and that none were weakened.
- For game feel, visuals and audio, try it yourself: an agent can't judge
  those.
- If an agent keeps making the same mistake, ask for the rule to be fixed
  in the handbook, not just the code.
- Every agent PR, big or small, needs a recorded review that passed. Since
  2026-12-21 the agent that wrote it runs that review itself: it starts a
  helper agent that hasn't seen its reasoning and has it try to break the
  change. Quicker than a separate session, and less independent, so
  each record says which kind it was. No person has to review anything.
- An author can't overrule another session's request for changes.
- Today agents work through the studio lead's GitHub account, so that
  check rests on trust. The planned fix gives agents their own limited
  accounts: [agent-identities.md](agent-identities.md).
- Mistakes that repeat in merged PRs become handbook rules.

## When a new model comes out
Rules written for an older model can hold a stronger one back. So at each
switch an agent tests agents on today's rules, cuts what no longer helps and
tests again. It keeps the studio lead's decisions, and only proposes dropping
one. Improvement runs check by themselves whether it is due.

## Choosing agents and models
AgentEvals measures how well each agent and model does ROMA's kind of work.
Check it before settling on one. Its scoreboard (the
Dashboard's **Agents** page) also shows how agents' real pull requests held
up. Each agent PR ends with how long the task took and how many tokens it
used, so slow tasks show up there.
