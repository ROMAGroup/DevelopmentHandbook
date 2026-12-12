# Game assets

How art, audio, animation, text and other content get from a tool into a
game, for any game.

## Source and exported files
- **Source files** (`.blend`, `.psd`, project files, raw recordings) are
  what people edit. **Exported files** are what the game loads.
- Only exported, game-ready files go in `assets/` in the game repo. Source
  files stay out of Git until large file storage is decided
  ([git.md](../standards/git.md)); then they go where that decision says.
- Export is repeatable: a script in `tools/` or a documented engine step,
  never a by-hand setting someone remembers.

## Naming and layout
- Lowercase, hyphens, no spaces: `enemy-crab-walk.ogg`.
- Folders by kind, then by feature: `assets/audio/sfx/`, `assets/art/ui/`.
- The game references assets by path or id from `data/`, never by a
  hard-coded name buried in code.

## Rights and privacy
- Commit only assets ROMA has the right to use. Every third-party asset
  gets a line in `assets/CREDITS.md`: name, source, licence, author.
- AI-generated assets follow the same rule: record the tool and its terms.
- Unannounced art, story and audio stay out of public repos
  ([game.md](game.md)).

## Checks
- CI checks every asset `data/` references exists, and every asset in
  `assets/` is referenced or listed as unused on purpose.
- CI checks size limits per asset kind once a game sets them, so the build
  doesn't bloat unnoticed.
- A PR that changes an asset includes a screenshot or clip of it in game.

## Open decisions
- Where large and source assets live (Git LFS, SourceControl's large file
  storage when built, or elsewhere). Default: outside Git.
- Asset formats per kind (textures, meshes, audio). Default: each game
  picks its engine's preferred formats and lists them in `AGENTS.md`.
