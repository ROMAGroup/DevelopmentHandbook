# Tools

ROMA's own development system. What each repo is for: About's
[repos.md](https://github.com/ROMAGroup/About/blob/main/repos.md). Commands and
detailed rules: the repo's `AGENTS.md`. This page is what they share.

- A tool exists to help make the games. Ship a small working version first.
- Many people and agents use it at once, from the start.
- Code is in the repo; the live server, its data and its config never are. Read
  config from environment variables. Fake data and one or two tested commands
  run it locally.
- Command-line output is plain, stable and scriptable. JSON output is versioned
  like any interface.
- Anything not meant to be public needs a login, and stores no more personal
  data than the feature needs ([secure-code.md](../standards/secure-code.md)).
- Deploys run only through the repo's pipeline
  ([deploys.md](../standards/deploys.md)).

## What to know before you open one
- **SourceControl** (priority 1): never lose data. A storage change needs crash
  and corruption tests and keeps old data readable. Security work has its own
  workflow, with a red team by a separate session. Agents never approve or sign
  check results there, and never hold those keys.
- **Dashboard** (priority 2): one place decides who sees what, by permission.
  History is append-only. A visible change updates the in-app guide in the same
  PR.
- **AgentEvals** (priority 3): results are append-only and written only by the
  harness, every run, failures too. A grader change comes before, and apart
  from, results that benefit from it.
- **Shared tooling** (`tools/` here): standard-library Python that every repo's
  CI runs. A change needs a unit test and must leave every repo green. A Rust
  port is planned ([stack-plan.md](../improvement/stack-plan.md)).

## Open decisions
- Hosting for Dashboard and Website. No default; never in a repo.
