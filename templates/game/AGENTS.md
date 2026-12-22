# <Game working title>

<One paragraph from GAME.md: what this game is. Only what may be public.>

How ROMA works: read
https://github.com/ROMAGroup/DevelopmentHandbook/blob/main/AGENTS.md first. It is
enough to start, and says when to open more; its game pages start at
areas/game.md. This file adds to it. Only this file holds agent instructions
here; `CLAUDE.md` and `GEMINI.md` import it.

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
