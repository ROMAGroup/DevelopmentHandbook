# DevelopmentHandbook

How to work on [ROMA](https://github.com/ROMAGroup/About), a game studio
building its own development system, then its games. Covers getting started,
coding standards, testing, review, Git, security, CI, speed, reporting,
releases, where work runs, and the engine, game, tools, UI and AI-agent work.
Written for the whole team, human developers and AI agents alike.

What ROMA is and why it does things lives in
[ROMAGroup/About](https://github.com/ROMAGroup/About). This repo only covers how.

**Start with [AGENTS.md](AGENTS.md).** Its "Which pages to read" table sends you
to the pages for your task. New here? Read
[standards/onboarding.md](standards/onboarding.md).

| Folder | Contents |
|--------|----------|
| [standards/](standards/) | Rules for every repo |
| [areas/](areas/) | Engine, game, tools, UI, agents |
| [templates/](templates/) | Files to copy into a ROMA repo |
| [improvement/](improvement/) | The continuous improvement directive and its log |

Each page ends with its open decisions and the default that applies until
they are made ([decisions.md](standards/decisions.md)). Check the handbook
with `python3 tools/check.py` (Python 3.11+, no dependencies).
