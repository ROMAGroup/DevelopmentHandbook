# DevelopmentHandbook

How to work on ROMA, written for the AI agents that do most of its
development: tools, web, engine, the game and the studio's other work.
Read this before changing any ROMA repo. Rules name roles ("the studio
lead", "the author", "the owner"), never one person or one machine.

> **This handbook applies in every ROMA repo, not only this one.** A repo's
> own `AGENTS.md` can add rules or override one for that repo, with the
> reason; if it says nothing on a topic, the handbook rule applies.

This file is the single source of truth for agent instructions in this repo.
`CLAUDE.md` and `GEMINI.md` only import it. Edit this file, never those two.

## Handbook vs About
- **About** ([ROMAGroup/About](https://github.com/ROMAGroup/About)) says *what*
  and *why*: the studio, the game, the team, priorities, decisions, the repo
  list and cross-repo rules.
- **This handbook** says *how*: how to write, test, review, secure, report
  and ship work in any ROMA repo.
- Never copy content from About into here. Link to it. If the two disagree,
  About wins on what and why, the handbook wins on how; fix the one that is
  wrong.

## How agents load context
Load only what the task needs, in order; stop when you have it:
1. [About/AGENTS.md](https://github.com/ROMAGroup/About/blob/main/AGENTS.md):
   org context, current priorities, hard rules.
2. This file: the rules for every repo and the task table below.
3. The pages the table names for your task. Each is under 4 KB.
4. The target repo's own `AGENTS.md`. Repo rules win for that repo only,
   and say why they differ.
5. Deeper pages a page links to, only when the work reaches them.

First task in a session: [standards/onboarding.md](standards/onboarding.md).

## Human section
`humans/` explains these rules for people, in plain words. **Agents write
it and keep it current, and never read it for guidance**: it is not part
of the load order, no agent page links to it, and if it disagrees with an
agent page the agent page wins. When your PR changes a rule people need to
know (how work gets in, safety, what agents will and won't do, an area's
status), update `humans/` in the same PR. `tools/check.py` keeps the two
apart.

## Which pages to read
| If you are... | Read |
|---------------|------|
| Doing anything | [standards/security.md](standards/security.md), [standards/git.md](standards/git.md), [standards/code-review.md](standards/code-review.md), [standards/review-before-merge.md](standards/review-before-merge.md), [standards/where-work-runs.md](standards/where-work-runs.md) |
| Starting a session | [standards/onboarding.md](standards/onboarding.md) |
| Writing a check, a permission or governance rule, or a test | [defect-patterns.md](standards/defect-patterns.md), [defect-edges.md](standards/defect-edges.md), [defect-follow-through.md](standards/defect-follow-through.md) |
| Agent accounts, GitHub Apps, keys or what an agent may do on GitHub | [standards/agent-identities.md](standards/agent-identities.md) |
| Writing a PR description, status update or result | [standards/reporting.md](standards/reporting.md) |
| Unsure who decides, or meeting a `TODO(...)` | [standards/decisions.md](standards/decisions.md) |
| Adding or changing a check, CI job, or agent instructions | [standards/speed.md](standards/speed.md) |
| Storing people, teams, roles, permissions, projects or other records | [standards/data-models.md](standards/data-models.md) |
| Writing Rust | [standards/rust.md](standards/rust.md), [standards/testing.md](standards/testing.md), [rivet.md](standards/rivet.md) |
| Writing another language | [standards/other-languages.md](standards/other-languages.md), [standards/testing.md](standards/testing.md), [rivet.md](standards/rivet.md) |
| Working on the engine | [areas/engine.md](areas/engine.md) |
| Working on any game: starting one, code, assets, shipping, system hookups | [areas/game.md](areas/game.md), then [game-start.md](areas/game-start.md), [game-code.md](areas/game-code.md), [game-assets.md](areas/game-assets.md), [game-ship.md](areas/game-ship.md) or [game-system.md](areas/game-system.md) as the task needs |
| Working on the development system: SourceControl, Dashboard, AgentEvals, shared tooling | [areas/tools.md](areas/tools.md) |
| Web work: the Website, Dashboard's web app, HTML reports | [areas/web.md](areas/web.md), [areas/ui.md](areas/ui.md) |
| Studio records, About, or business work (team, money, press, sales) | [areas/studio.md](areas/studio.md) |
| Building or changing any screen people use | [areas/ui.md](areas/ui.md), [agent-operable-ui.md](standards/agent-operable-ui.md) |
| An AI agent, or running agents on ROMA work | [areas/agents.md](areas/agents.md) |
| Running improvement cycles (re-read each session and after compaction) | [improvement/directive.md](improvement/directive.md), [log.md](improvement/log.md), [stack-plan.md](improvement/stack-plan.md) |
| Touching more than one repo | [About/working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md) |
| Creating or setting up a repo | [standards/repos.md](standards/repos.md), [templates/](templates/) |
| Adding CI | [standards/ci.md](standards/ci.md) |
| Writing docs | [standards/documentation.md](standards/documentation.md) |
| Cutting a release, versioning an interface, or deploying | [standards/releases.md](standards/releases.md), [deploys.md](standards/deploys.md) |

## Rules for every ROMA repo
These apply everywhere. Pages above add detail; none of them relax these.
1. Read About's priorities first. Do not add scope no priority needs. If
   unsure, ask.
2. Never claim something works without running it. Paste the command and its
   result in the PR. "Not tested" beats a guess
   ([reporting.md](standards/reporting.md)).
3. If a check fails, fix the cause. Never skip, weaken or delete a test,
   lint or check to get green.
4. All ROMA repos are public. Never commit secrets, credentials, real studio
   data, private game details or a local machine's private paths. See
   [security.md](standards/security.md).
5. One task, one branch, one pull request, in one repo. See
   [git.md](standards/git.md).
6. **Cloud by default.** When a change needs local or interaction testing,
   pull the latest locally, test and edit there, then push. The repo is the
   only hand-off ([where-work-runs.md](standards/where-work-runs.md)).
7. **Agents merge their own PRs**, with no confirmation and no human review
   (About's AGENTS.md, 2026-12-12). **Every PR, any size, first passes a
   review that you run yourself with a fresh subagent**, recorded for its
   head ([review-before-merge.md](standards/review-before-merge.md)); put your
   session id in every commit and PR. Check the branch's changes
   against the current `main` and fix any conflict or failing check; then
   **squash-merge with `tools/merge_pr.py`, the only way to merge**; it
   refuses unless every rule holds. A repo's extra steps, such as SourceControl's red-team review,
   come first. Details: [code-review.md](standards/code-review.md#merging).
8. Big decisions go in
   [About/decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md),
   not in code comments or here.
9. `TODO(<owner>)` marks a decision only that owner can make. Never fill one
   with a guess. Follow the stated default if there is one, otherwise ask
   ([decisions.md](standards/decisions.md)).
10. Lead every report with the result, back it with evidence, and report
    failures as plainly as successes.

## Layout
| Path | What goes there |
|------|-----------------|
| `standards/` | Rules that apply to every repo: how to start, decide, write, test, review, report, secure, ship; Git, CI, speed, docs, releases, repo setup, data models; defect patterns found by review. |
| `areas/` | Extra rules for one kind of work: tools, web, UI, engine, game, studio, agents. |
| `humans/` | The same rules for people. Agents maintain it and never read it for guidance. |
| `templates/` | Files to copy into repos: `AGENTS.md`, PR template, `INTERFACES.md`, `dependabot.yml`, and `game/` for a new game repo. |
| `improvement/` | The improvement directive, its log of cycles, and plans. |
| `tools/check.py` | Checks this handbook: links, reachability, budgets, agent files, no names, no agent links to `humans/`. |
| `tools/repo_standard.py` | Checks any ROMA repo against [repos.md](standards/repos.md). Every repo's CI runs it through `.github/workflows/repo-standard.yml`. |
| `tools/review_gate.py` | Sets the `review-gate` status: every PR needs a recorded review pass ([review-before-merge.md](standards/review-before-merge.md)). Repos run it via `review-gate.yml`. |
| `tools/merge_pr.py` | The only way agents merge: checks every rule on the head, then squash-merges ([code-review.md](standards/code-review.md#merging)). |
| `tools/ci_budget.py` | Fails a slow CI run ([speed.md](standards/speed.md)) or one with a failed job. Repos run it via `ci-budget.yml`. |

## Keeping this handbook updated
- A rule belongs here if it applies to more than one repo. One-repo rules go in
  that repo's `AGENTS.md`. Facts about ROMA go in About.
- Change a rule only when the studio lead asks for it, by PR, with the
  reason in the description. The agent then self-merges it like any other PR
  ([decisions.md](standards/decisions.md#changing-this-handbook)).
- Write for the team: name a role, never a person, a person's machine or a
  folder on it. `tools/check.py` fails a page that names a person.
- Every page: a one-line purpose, rules as short bullets, then an "Open
  decisions" list (question and default). Fits on a screen or two, under the
  size budget in [speed.md](standards/speed.md). Write rules, not essays;
  split detail into a linked page rather than growing one.
- When a decision is made, replace its item with the rule and delete it.
- When a rule changes, update every page that mentions it in the same PR.
- Add a page only when a real rule needs a home; link it from the table.
- Run `python3 tools/check.py` before every PR and the `tools` unit tests
  after a tool change; CI runs both.
