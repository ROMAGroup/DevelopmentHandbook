# Tools, apps and sites

Covers ROMA's non-game repos:
[Dashboard](https://github.com/ROMAGroup/Dashboard),
[SourceControl](https://github.com/ROMAGroup/SourceControl),
[DevelopmentPlatform](https://github.com/ROMAGroup/DevelopmentPlatform),
[Website](https://github.com/ROMAGroup/Website) and
[AgentEvals](https://github.com/ROMAGroup/AgentEvals). What each is for lives in
About's [repos.md](https://github.com/ROMAGroup/About/blob/main/repos.md).

## All tools
- A tool exists to help make the game. If a tool isn't unblocking a listed
  priority, it waits.
- Code lives in the repo; the live server, its data and its config live
  elsewhere and never in the repo. Read config from environment variables.
- Ship a working small version first, then improve it.
- Each tool documents how to run it locally with fake data, in one or two
  commands.

## Apps and servers (Dashboard, Website)
- Anything not meant to be public requires login. See
  [security.md](../standards/security.md).
- Store no more personal data than the feature needs.
- Deploys are repeatable from the repo's docs, not from someone's memory.

## SourceControl
- Source-available but proprietary: read its licence before reusing anything.
- A version control system must never lose data. Changes to storage or the
  on-disk format need tests that cover crash and corruption cases, and keep old
  data readable.

## Decided by Pranav
- TODO(Pranav): web stack and hosting for Dashboard and Website.
- TODO(Pranav): what DevelopmentPlatform is (About's repos.md has the same
  TODO).
- TODO(Pranav): who can deploy, and where.
