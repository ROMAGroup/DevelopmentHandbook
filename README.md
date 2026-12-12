# DevelopmentHandbook

How to work on [ROMA](https://github.com/ROMAGroup/About), a game studio
building its own development system, then its games. Most development is
done by AI agents, so the handbook is written for them.

**People: start with [humans/](humans/README.md).** It explains the same
rules in plain words. Agents write and update it.

**Agents: start with [AGENTS.md](AGENTS.md).** Its task table sends you to
the pages you need. Never read `humans/` for guidance.

| Folder | Contents | For |
|--------|----------|-----|
| [standards/](standards/) | Rules for every repo | Agents |
| [areas/](areas/) | Tools, web, UI, engine, game, studio work, agents | Agents |
| [improvement/](improvement/) | The continuous improvement directive and its log | Agents |
| [templates/](templates/) | Files to copy into a ROMA repo | Both |
| [humans/](humans/README.md) | The rules, explained for people | People |

Check the handbook with `python3 tools/check.py` (Python 3.11+, no
dependencies).
