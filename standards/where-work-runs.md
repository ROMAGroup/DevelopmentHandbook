# Where work runs

Cloud by default. A local machine for what the cloud can't test. The studio
lead's Chrome for steps on a page they are signed in to.

## Local testing
Some things need a real machine: a desktop or phone UI, real OS features (file
locks, a GPU, audio, a controller), timing that a shared runner distorts,
anything a person must feel.
- Pull the latest first, test there, and make the fixes there too. Bouncing
  each edit between cloud and local wastes time and tokens. Push when done;
  the repo is the only hand-off.
- In the PR, say what was tried on which OS, with output or a picture. Keep the
  machine's paths, user and host names out.
- No local machine in reach? Mark that part "not tested" and carry on.

## Browser steps: do them in Chrome
When the studio lead's task needs a step on a page they are signed in to (a
GitHub, App or host setting), do it in their Chrome when it is connected
(studio lead, 2026-12-21).
- Never ask whether to use Chrome or who should do it, and don't hand over
  manual steps instead. If Chrome isn't connected, say so and give the steps.
- Reload the page, check that the change held, and report it.
- This settles who does a step, not whether it may be done. What needs the
  studio lead's yes still does, unless their task names that change.
- Never type, read or copy a password, code or key. That part is theirs.

## Unattended agents
Agents with permission prompts off run only in a VM, container or throwaway
account, locally too.

## Open decisions
- Which machines and systems the studio tests on. Default: whatever a team
  member offers.
