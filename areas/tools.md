# Tools

ROMA's development system: the repos that help make the game. What each is
for lives in About's
[repos.md](https://github.com/ROMAGroup/About/blob/main/repos.md); each
repo's own `AGENTS.md` has its commands and detailed rules. This page is
what they share, plus what to know before you open one.

## All tools
- A tool exists to help make the game. If it isn't unblocking a listed
  priority, it waits.
- Code lives in the repo; the live server, its data and its config live
  elsewhere. Read config from environment variables.
- Ship a working small version first, then improve it.
- Each tool documents how to run it locally with fake data, in one or two
  commands, and those commands are tested.
- Screens follow [ui.md](ui.md), browser code [web.md](web.md).
  Command-line output stays plain, stable and scriptable; JSON output is
  versioned like any interface.
- Built for many people and agents at once, from the start.

## SourceControl
ROMA's own version control. Priority 1.
- Source-available, proprietary: never copy its code elsewhere.
- Never lose data: storage changes need crash and corruption tests and
  keep old data readable.
- Security work follows its own workflow (research, threat model, build,
  audit, red team by a separate session). Every mitigated threat has a test.
- Agents never approve or sign check results there, and never hold those
  keys.
- Next steps: its `BUILD.md`.

## Dashboard
The studio's internal app and people directory. Priority 2.
- Access rules go through one place; permissions, never role names.
- History is append-only. No real data in code, tests or screenshots.
- Any visible change updates its in-app usage guide in the same PR.

## AgentEvals
Measures how well agents make games. Priority 3.
- Results are append-only and written only by the harness. Record every
  run, including failures, with exact model, trial count and spread.
- A grader change bumps the eval's version and lands before any results
  that benefit from it.

## Shared tooling (this handbook, CI)
- `tools/` here is standard-library Python that every repo's CI runs; a
  change to it needs a unit test and must keep every repo green. A Rust
  port is planned ([stack-plan.md](../improvement/stack-plan.md)).
- CI rules: [ci.md](../standards/ci.md); budgets: [speed.md](../standards/speed.md).

## Apps and servers
- Anything not meant to be public requires login
  ([secure-code.md](../standards/secure-code.md)).
- Store no more personal data than the feature needs.
- Deploys are repeatable from the repo's docs, not from memory, and run
  only through the repo's pipeline ([deploys.md](../standards/deploys.md)).

## Open decisions
- Hosting for Dashboard and Website. No default; never in a repo.
