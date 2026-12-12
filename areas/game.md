# Game

How to work on ROMA's games. Games come after the development system
(About's [company.md](https://github.com/ROMAGroup/About/blob/main/company.md)),
so no game repo exists yet. The game's pitch, pillars and platforms are
open decisions for the studio lead, and the ideas so far are private: they
are in no repo. Work without them and don't ask. This page holds the rules
that do not depend on them, and marks the ones that do.

## Before building a feature
- Check it supports a design pillar in About's
  [game.md](https://github.com/ROMAGroup/About/blob/main/game.md) and a
  listed priority. Until pillars exist, no game feature is built.
- Prototype the smallest version that answers "is this fun?" before polishing.
- Write down the question the prototype answers, and its answer, in the PR.

## Code
- Game code uses the engine's public API only
  ([engine.md](engine.md)). If the engine is missing something, open an
  issue on the engine repo (About's
  [working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md)).
- Tuning values (speeds, damage, timings) live in data files, not hard-coded,
  so designers can change them without a rebuild.
- Game logic gets tests where code can check the result: rules, scoring,
  save and load. Seed randomness so runs repeat.

## Feel, visuals and audio
Code can't judge these. A PR that changes them includes:
- what changed and why,
- a short clip or screenshot before and after,
- what a reviewer should try in-game.

Play it yourself first, locally
([where-work-runs.md](../standards/where-work-runs.md)), and say what you
tried. "Feels better" needs the before and after clip to back it.

## Assets
- Only commit assets ROMA has the right to use. Record the source and licence
  of every third-party asset (for example `assets/CREDITS.md`).
- Never commit unannounced story, art or other private game details to a
  public repo.
- Keep source files (`.blend`, `.psd`) out of Git until large file storage
  is decided ([git.md](../standards/git.md)).

## Waits on the game's decisions
These get rules once the pitch exists; until then, nothing here is built:
genre-specific systems, platforms and input, content pipeline, build and
distribution ([releases.md](../standards/releases.md)), performance budgets
([engine.md](engine.md)).

## Open decisions
- The pitch, pillars, platforms and target player (About's game.md).
- Asset formats and naming conventions.
- Where large and private assets are stored.
- Who signs off on game feel and art direction. Default: the studio lead.
- Playtesting process.
