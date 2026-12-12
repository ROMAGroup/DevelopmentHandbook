# <Game working title>

<One paragraph from GAME.md: what this game is. Only what may be public.>

Org context: read https://github.com/ROMAGroup/About/blob/main/AGENTS.md first.
How to work: follow https://github.com/ROMAGroup/DevelopmentHandbook/blob/main/AGENTS.md,
including its game pages (areas/game.md). Rules below only add to or override it.
Cross-repo rules: https://github.com/ROMAGroup/About/blob/main/working-across-repos.md

This file is the single source of truth for agent instructions in this repo.
`CLAUDE.md` and `GEMINI.md` only import it. Edit this file, never those two.

## Status
<What plays today, what doesn't. Current milestone.>

## Engine and languages
<Engine and version, as recorded in About's decisions.md. Languages, formatter, linter.>

## Build, run and test
```sh
<build>
<run>
<test: headless rules, replays, smoke test>
```
Local and interaction testing (feel, controls, devices):
```sh
<exact commands to run locally, and what to try by hand>
```

## Layout
| Path | What goes there |
|------|-----------------|
| `GAME.md` | Public brief: pitch, pillars, what it is not, status. |
| `data/` | Tuning values, levels, text. |
| `assets/` | Exported assets and `CREDITS.md`. |
| `tests/` | Headless tests. |

## Game-specific rules
<Only rules that differ from the handbook, each with the reason.>
