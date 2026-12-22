# Deploys

How a ROMA service reaches production: only through its repo's deploy
pipeline, never by hand (studio lead, 2026-12-14). Example:
[Rivet's docs/fly.md](https://github.com/ROMAGroup/Rivet/blob/main/docs/fly.md#automated-deploys).

## Who does what
- **The studio lead** owns what costs money or holds a credential: a new
  service or host, paid resources, the first deploy, the deploy token, the
  `production` environment and the kill switch.
- **Agents** merge to `main`; the pipeline deploys. Agents never deploy by
  hand, never start a deploy workflow (Rivet's restart below is the one
  exception), and never create, read or change a deploy token, environment
  or kill switch.

## Rivet: update it and deploy it without asking
Agents change Rivet, merge it and let it deploy without asking the studio
lead first or waiting to be told (studio lead, 2026-12-21).
- Merging to Rivet's `main` is the deploy. Report it live only when the
  `deploy` log says `deployed <commit>`: "skipped" and "nothing to do" end
  green too and check nothing.
- Read a failed run's log. If a passing error (a network one, say) stopped
  it before the line `deploying <commit>`, you may start it again on `main`
  with `migrations` left at `no`. After that line, never: fix it and merge.
- Only the asking goes. Tests, the recorded review, `review-gate` and every
  refusal of the pipeline stay. So does each other step that needs the
  studio lead: `migrations` set to `yes`, spending, deleting, access,
  secrets and restoring a snapshot.
- It covers Rivet only, not another service or a new one.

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
- Deploys a change that can't be rolled back (a new schema migration) only
  after a finished snapshot of the data, taken in the same run, and never
  rolls one back on its own (studio lead, 2026-12-21). Without the
  snapshot, when a shipped migration is gone or edited, or when the running
  commit is unknown, it refuses until the studio lead starts it by hand.
- Takes that snapshot before every deploy, so a broken backup step shows
  before a migration needs it. With no migration, a failed snapshot only
  warns: the old build can go back.
- Keeps its logic in a script that CI tests against a pretend provider,
  with a case for every decision it makes.

## Changing a pipeline
- A PR that changes `deploy/`, `.github/workflows/deploy*.yml` or the
  host's config (`fly.toml`, which sets what the service costs) is named
  in the `review-gate` status, renames included, so its review looks there
  first ([review-before-merge.md](review-before-merge.md)).
- That covers those files only. Any workflow on `main` can name the
  `production` environment; repo-standard fails one that does outside
  `deploy*.yml`, and only a required reviewer on it stops it outright.
- A new pipeline is a new deploy path: the studio lead sets up its token,
  environment and kill switch before it does anything.

## Open decisions
- Required reviewer on `production` environments. Default: the studio
  lead's choice per repo; without one, the rules above are all that stop a
  hand-started deploy or another workflow using the token.
