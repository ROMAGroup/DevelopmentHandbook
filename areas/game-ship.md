# Building, testing and shipping a game

## Build
- CI builds the game on every PR for its main platform, headless, inside
  the [speed budgets](../standards/speed.md). Other platforms build after
  merge (tier 3).
- Every build records its version, commit and settings, so any build can
  be traced and rebuilt from the repo.
- Release builds are made by CI from a tag, never on someone's machine.

## Test
- Rules, scoring, save/load and anything with a right answer: headless
  tests ([testing.md](../standards/testing.md)).
- Replay tests: record inputs with a fixed seed, replay, compare the end
  state. They catch broken determinism and gameplay regressions.
- Smoke test: the game boots, loads its first level and runs a few seconds
  without errors, in CI.
- Automated playtest: bots play many matches with every invariant check
  on (no lost material, no tunnelling, replays match). Bots alone miss
  what they never do, so a random-input player presses every button too.
  Its checks fail CI; a warning follows
  [defect-patterns.md](../standards/defect-patterns.md#follow-through).
- Performance: benchmarks against the game's frame-time budget.
- Feel, visuals, audio and controls: people, locally
  ([where-work-runs.md](../standards/where-work-runs.md)).

## Playtesting
- Each playtest has a question ("Is the jump readable?"), a build id, the
  players, what they did and what was learned, written down in the game's
  `docs/` or in Dashboard as a meeting or note.
- Playtesters outside the studio need the studio lead's go-ahead, and see
  only builds meant for them.
- Fix or log every bug a playtest finds before the next one.
- No report calls a build playable, fun or done until a person has played
  that build locally; until then say "not playtested by a person".

## Release
- Versions and changelog per [releases.md](../standards/releases.md).
- Anything players or outsiders can see (store page, build, trailer, post)
  needs the studio lead's go-ahead. Agents never publish.
- Before a release: all checks green on all platforms, a full playtest of
  the release build, credits complete, no private or debug content left in.

## Open decisions
- Where builds are distributed (store, itch.io, private playtest channel).
  No default; per game.
- Playtesting process and tools. Default: the above, by hand.
