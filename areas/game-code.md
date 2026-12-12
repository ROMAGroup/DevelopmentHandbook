# Game code and tooling

Conventions for game code in any engine.

## Engine
- Which engine a game uses is the studio lead's choice per game, recorded
  in About's decisions.md. ROMA plans its own engine
  ([engine.md](engine.md)), but it is not built yet; don't assume one.
- Keep the engine behind a thin layer the game owns (input, rendering
  calls, audio, files), so rules and data don't depend on it.
- Use the engine's public API only. Never patch engine code inside a game
  repo.

## Structure
- Separate simulation (rules, state) from rendering, audio and input, so
  the simulation runs headless in tests and CI.
- Tuning values (speeds, damage, timings, costs) live in `data/`, loaded at
  start, never hard-coded, so they change without a rebuild.
- Seed every random source from one place, so a run can be replayed.
- No allocation, file I/O or blocking calls in the per-frame hot path
  without a reason in the PR.
- Platform code behind one module per platform, not scattered checks.
- Save files carry a version and stay loadable by newer builds.

## Languages
- Rust by default ([rust.md](../standards/rust.md)). An engine with its own
  language (for example a scripting language) is fine for that engine's
  side; the repo's `AGENTS.md` names it and its formatter and linter
  ([other-languages.md](../standards/other-languages.md)).

## Tooling
- One command builds, one runs, one tests; they go in `AGENTS.md`.
- Editors and pipelines a game needs are tools: they live in `tools/` or,
  once two games need one, in a shared repo the studio lead approves.
- Debug views (frame time, entity counts, seeds) are built in early and
  stay out of release builds.

## Performance
- Each game sets its own frame-time and memory budgets per platform in
  `docs/design.md` once its platforms are chosen, and benchmarks guard them.
- A performance change includes before and after numbers from the same
  machine, and how they were measured.
