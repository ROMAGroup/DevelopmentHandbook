# How we work

The handbook's rules, in short. The full versions are in the agent pages.

## What we build
- Only what About's current priorities need. Today: SourceControl, then
  Dashboard, then AgentEvals. The engine, the Website and the game wait.
- The smallest thing that works, then better.

## How a change gets in
- One task, one branch, one pull request, in one repo.
- Every change comes with proof it works: the commands run and their
  output. "Not tested" is said out loud, never hidden.
- Tests are never weakened or skipped to get a green check.
- Whoever opened the pull request (usually an agent) has a fresh helper
  agent try to break it, fixes what that finds, records the result and
  squash-merges it with a tool that refuses unless every check passed, the
  review passed and the branch is up to date. No one waits for a human
  review.
- Every branch ends merged or deleted. Tests a reviewer writes go into
  the fix, so they land in `main` instead of on a forgotten branch.
- A warning a check prints is fixed, owned or made a failure; it is never
  left to repeat on every merge.

## Where work happens
- In the cloud by default.
- When something has to be tried on a real computer (clicking through an
  app, a device, how a game feels), pull the latest code to a local machine,
  test and fix it there, then push. The repo is the only hand-off.
- Steps on a web page the studio lead is signed in to: the agent does them
  in the studio lead's Chrome when it is connected.

## Keeping things safe
- Every ROMA repo is public. No passwords, keys, real studio data, private
  game ideas or anyone's personal details go in a repo, ever.
- If a secret leaks, revoke it first, then tell the studio lead privately:
  [when-something-leaks.md](when-something-leaks.md).
- More: [security.md](security.md).
- Agents with permission prompts turned off run only in a container, VM or
  throwaway account.

## Speed
Checks must stay fast: a CI job over 5 minutes or a run over 10 fails.
Any CI job that fails blocks the merge, even one GitHub doesn't require.
Slow checks move to after the merge instead of being dropped.

## Decisions
The studio lead decides anything not already written down. Open questions
are marked `TODO(<owner>)` with a default that applies meanwhile. Big
decisions are recorded in About's decisions page.

## Reporting
Lead with the result, show the evidence, and report failures as plainly
as successes.
