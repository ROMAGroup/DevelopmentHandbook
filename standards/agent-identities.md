# Agent identities

Which GitHub account or App each kind of agent work acts as, and what it
may do. **Status: on hold; don't switch a repo.** Identity mode counts only a
review by `roma-reviewer[bot]`. Since 2026-12-21 the agent that wrote a PR runs
its review (studio lead), so a switched gate would refuse every PR. No repo has
switched, and [review-before-merge.md](review-before-merge.md) applies in all
of them. The rest of this page is the plan as designed, not rules in force.

## Why
Today every agent acts as the studio lead's admin account. GitHub can't
tell builder from reviewer from person, an admin token can change the rules
that protect `main`, and the gate and scoreboard trust session ids agents
write.

## Identities
| Identity | Who acts as it | GitHub rights |
|----------|----------------|---------------|
| `roma-agent` (machine user) | Every builder agent session | Write role: branches, PRs, merging once required checks pass. No settings, rules, secrets or environments. |
| `roma-review-gate` App | The `review-gate` workflow only | Commit statuses write; pull requests and contents read |
| `roma-reviewer` App | The independent AI reviewer only | Pull requests write (its reviews); contents write, used only for ledger PRs in AgentEvals |
| The workflow's own token | Scoreboard, evals, other read-only runs | Read. No new identity: all repos are public. |
| The studio lead's account | People only: settings, Apps, keys | Admin. Never connected to an agent. |

## Rules
- Builder agents act only as `roma-agent`. Never ask for, hold or use an
  admin account, an App key or the reviewer's token, and never put one in
  a repo, PR, chat or session.
- A pass is a GitHub review by `roma-reviewer[bot]` on the PR's head.
  `review-gate` counts nothing else, and never a review by the PR's author.
- `review-gate` is required with the gate App as its only allowed source,
  with no bypass, admins included.
- Every PR needs a pass, so no small PR can weaken the gate or reach a
  key, `.github/` and the gate included.
- App keys live only in an environment limited to `main` (`review-gate`
  in each repo, `reviewer` in AgentEvals), read only by workflows that run
  from `main` and never check out PR code.
- The login proves the role. Session ids and model trailers still say which
  session and model, and stay self-reported: keep writing them.

## Migration
1. The studio lead creates the account, Apps and keys (the step-by-step is
   in the human section, "agent identities").
2. Pilot on Website: copy
   [templates/workflows/review-gate-app.yml](../templates/workflows/review-gate-app.yml)
   over its `review-gate.yml`, then show with test PRs: a PR of any size
   waits; a review by `roma-agent` is ignored; a
   pass by the reviewer App turns it green; a branch workflow can't read
   the key; `roma-agent` can't merge a red PR or change settings.
3. Each other repo switches in its own PR, AgentEvals and the handbook
   last (they hold the reviewer and the gate).
4. Retire ledger approval files and the session-id mode.

## Open decisions
- Once this switches, do agents still do browser steps in the studio lead's
  Chrome, which is signed in as the admin account? Default: ask when the
  first repo switches; until then
  [where-work-runs.md](where-work-runs.md#browser-steps-do-them-in-chrome)
  holds, and keys stay the studio lead's.
- Reviewer host: an AgentEvals Actions job on the studio lead's plan
  token, or a separate session. Default: the Actions job, since builders
  share one claude.ai account and could reach a reviewer session's key.
