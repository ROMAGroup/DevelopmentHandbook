# Game

The game is at the idea stage. What it is lives in About's
[game.md](https://github.com/ROMAGroup/About/blob/main/game.md). This page is
how to work on it. The game repo does not exist yet.

## Before building a feature
- Check it supports a design pillar in About's game.md and a listed priority.
  If it supports neither, don't build it; ask.
- Prototype the smallest version that answers "is this fun?" before polishing.
- Write down the question the prototype answers, and its answer, in the PR.

## Code
- Game code uses the engine's public API only. If the engine is missing
  something, open an issue on the engine repo (see About's
  [working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md)).
- Tuning values (speeds, damage, timings) live in data files, not hard-coded,
  so designers can change them without a rebuild.
- Game logic gets tests where the result can be checked in code: rules,
  scoring, save and load.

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
  of every third-party asset in the repo (for example `assets/CREDITS.md`).
- Never commit unannounced story, art or other private game details to a
  public repo.
- Keep source files (for example `.blend`, `.psd`) out of Git unless large
  file storage is set up. See [git.md](../standards/git.md).

## Open decisions
- Asset formats and naming conventions.
- Where large and private assets are stored.
- Who signs off on game feel and art direction. Default: the studio lead.
- Playtesting process.
