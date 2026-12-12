# Games and the development system

How a game repo plugs into ROMA's own tools, so every game gets the same
tracking, history and measurement.

## Dashboard
- Register the game as a **project** in Dashboard's software health, linked
  to its repo, with visibility `studio` or `team` until the game is announced, never
  `public` before then.
- Its CI reports each run with Dashboard's `report-action` (tests,
  coverage, benchmarks, security counts), authenticated by GitHub OIDC, so
  no secret is stored. Give the job `permissions: id-token: write`. The
  server address is a repository variable (`DASHBOARD_URL`), never in the
  repo; run the step only when it is set. Driftlight's `ci.yml` is the
  working example.
- Give the game a team in Dashboard; milestones, goals, playtests and
  meetings for it are entries there, not files in the repo.
- Frame time, build size and load time are good **monitors** to log.

## SourceControl
- Game repos start on Git (GitHub) like every repo today.
- SourceControl is built for games: many agents at once, private files
  encrypted in a public repository, huge files. `sc git import` and
  `sc git export` already round-trip a Git repo; move a game over only
  when the studio lead decides SourceControl is ready to host it.
- Until then, its private-file policy is the plan for unannounced content,
  not a reason to commit it to Git.

## AgentEvals
- Before choosing an agent, model or workflow for a game's work, check
  AgentEvals results for that kind of task; if there are none, say "not
  measured".
- When a game hits a task agents keep getting wrong, add an eval for it to
  AgentEvals (Rust first, hidden tests, seeded inputs), without any private
  game details: AgentEvals is public.

## The handbook and About
- The game's `AGENTS.md` links this handbook and About like every repo.
- Rules only that game needs go in its `AGENTS.md`; rules for every game
  go in these pages.

## Open decisions
- When games move from Git to SourceControl. No default; the studio lead
  decides.
