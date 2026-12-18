# Deploys

How a ROMA service reaches production: only through its repo's deploy
pipeline, never by hand (studio lead, 2026-12-14). Example:
[Rivet's docs/fly.md](https://github.com/ROMAGroup/Rivet/blob/main/docs/fly.md#automated-deploys).

## Who does what
- **The studio lead** owns what costs money or holds a credential: a new
  service or host, paid resources, the first deploy, the deploy token, the
  `production` environment and the kill switch.
- **Agents** merge to `main`; the pipeline deploys. Agents never deploy by
  hand, never start a deploy workflow, and never create, read or change a
  deploy token, environment or kill switch.

## Every pipeline
- Runs after CI passes on `main`, and checks CI passed on that exact commit.
- Deploys only the newest commit on `main`, never one older than what runs.
- Stops at once, before reading any secret, unless its kill switch (a
  repository variable, unset means off) is `on`.
- Uses a token scoped to the one app, kept in a `production` environment
  that only `main` may use. Never prints it.
- Runs one deploy at a time and never cancels one in progress.
- Checks health after deploying, again after a pause with no retries, and
  that the new build is the one running.
- Rolls back automatically to the previous build and config when a check
  fails, checks that too, and fails the run either way.
- Refuses a change that can't be rolled back (a schema migration) unless
  started by hand by the studio lead, and never rolls one back on its own.
- Keeps its logic in a script that CI tests against a pretend provider,
  with a case for every decision it makes.

## Changing a pipeline
- A PR that changes `deploy/` or `.github/workflows/deploy*.yml` waits for
  the independent reviewer whatever its size (`tools/review_gate.py`), so
  no self-merged change can misuse the token.
- A new pipeline is a new deploy path: the studio lead sets up its token,
  environment and kill switch before it does anything.

## Open decisions
- Required reviewer on `production` environments. Default: the studio
  lead's choice per repo; without one, the rule above is all that stops a
  hand-started deploy.
