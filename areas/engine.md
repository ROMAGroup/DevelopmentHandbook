# Engine

ROMA builds its own engine instead of using Unity, Unreal or Godot (About's
[decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md)).
The engine repo does not exist yet and is not a current priority. These
rules apply once it does.

## Scope
- The engine exists to ship ROMA's game. Build only what the game needs next,
  per About's priorities. No general-purpose features "for later".
- Before building a system, check whether a maintained crate already does it
  well enough (windowing, audio decoding, maths). Writing our own is for parts
  that matter to the game or where crates fall short; say which in the PR.
- Keep game code out of the engine. The engine knows nothing about the game's
  rules or content.

## Code
- Follow [rust.md](../standards/rust.md). Engine code is where `unsafe`,
  if allowed, will live, so it is reviewed hardest.
- Keep the simulation separate from rendering, audio and input, so it can be
  tested without a window or GPU.
- Platform-specific code lives behind one module per platform, not scattered
  `#[cfg]` blocks.
- No allocation, file I/O or blocking calls in the per-frame hot path without a
  reason in the PR.

## Testing and performance
- Simulation logic gets unit tests that run headless in CI.
- Anything that needs a GPU, a window, audio or a controller is tested
  locally ([where-work-runs.md](../standards/where-work-runs.md)); the PR
  names the OS and hardware class, not the machine.
- A change meant to improve performance includes before and after numbers from
  the same machine, and how they were measured.
- A change that might slow a hot path includes a benchmark in `benches/`.

## Open decisions
- Target platforms and graphics API(s). Depends on About's
  [game.md](https://github.com/ROMAGroup/About/blob/main/game.md).
- Frame time and memory budgets.
- Whether the simulation must be deterministic (needed for replays,
  rollback netcode or lockstep).
- Engine architecture (ECS or not) and workspace layout.
- First-party crates vs. external crates for core systems.
- Engine repo name and licence.
