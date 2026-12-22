# Games

ROMA will make many different games, of every size. These pages are a
game-agnostic guide: they hold for any game the studio starts, whatever its
genre, engine or platform. Driftlight, a practice game, is
the first; real games come after the development system (About's
[company.md](https://github.com/ROMAGroup/About/blob/main/company.md)).

## Which page
| Doing | Read |
|-------|------|
| Starting a new game, or its repo layout | [game-start.md](game-start.md) |
| Game code, engine and tooling | [game-code.md](game-code.md) |
| Art, audio and other assets | [game-assets.md](game-assets.md) |
| Building, testing, playtesting, releasing | [game-ship.md](game-ship.md) |
| Connecting a game to Dashboard, SourceControl, AgentEvals | [game-system.md](game-system.md) |

## Rules for every game
- One game, one repo, created from [templates/game/](../templates/game/)
  once the studio lead approves the game.
- Each game has its own pitch, pillars and scope, written down before
  features are built. A feature that supports no pillar of its game is not
  built; ask.
- Unannounced story, art and design are private. Repos are public, so they
  go in a game repo only once SourceControl can hold them encrypted, or
  stay outside GitHub ([security.md](../standards/security.md)).
- Prototype the smallest version that answers "is this fun?" before
  polishing. The PR says what question it answered, and the answer.
- Code can't judge feel, visuals or audio. A PR that changes them has a
  short clip or screenshot before and after and says what to try; play it
  yourself first, locally ([where-work-runs.md](../standards/where-work-runs.md)).
- Games never fork shared code. A missing engine or tool feature is an issue
  on that repo (About's
  [working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md)).

## Open decisions
- Which games to make, and when. The studio lead decides each one.
- Who signs off on feel and art direction for a game. Default: the studio
  lead, or an owner they name for that game.
