# Starting a game

How a new game goes from idea to a repo agents can work in.

## Before the repo
1. The studio lead approves the game: a new repo is a big decision
   ([repos.md](../standards/repos.md#creating-a-new-repo)).
2. Write its one-page brief: pitch, 3 to 5 pillars, what it is not, target
   player, size (prototype, small, large) and target platforms. Keep the
   private parts outside GitHub; the repo gets only what may be public.
3. The studio lead picks its engine and records it in About's
   [decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md)
   ([game-code.md](game-code.md#engine)).

## Create the repo
- Name: the game's working title, PascalCase, under ROMAGroup. Never
  reused.
- Copy [templates/game/](../templates/game/) and every file
  [repos.md](../standards/repos.md) requires. Turn on "Automatically delete
  head branches".
- Add it to About's `repos.md`, with its owner.
- First PR: the skeleton builds, one headless test runs, CI is green.

## Repo layout
| Path | What goes there |
|------|-----------------|
| `GAME.md` | The public brief: pitch, pillars, what it is not, status. |
| `AGENTS.md` | Build, run and test commands; engine; game-specific rules. |
| `src/` or the engine's own layout | Game code. |
| `data/` | Tuning values, levels, text: data, not code. |
| `assets/` | Exported, game-ready assets, plus `assets/CREDITS.md`. |
| `tests/` | Headless rule, save/load and replay tests. |
| `benches/` | Hot-path benchmarks and frame-time checks. |
| `tools/` | Game-specific scripts and editors, if any. |
| `docs/design.md` | How the game's systems work and why. |

## First milestones
1. A playable prototype of the core loop, ugly is fine.
2. The pillar test: does it feel like the brief? Playtest it
   ([game-ship.md](game-ship.md#playtesting)).
3. Only then content, polish and the rest of the system hookups.

## Open decisions
- Whether each game also gets a private, non-GitHub space for unannounced
  design. Default: keep it outside GitHub until SourceControl hosts games.
