# DevelopmentHandbook

How to work on ROMA. Every developer, human or AI, reads this before changing
any ROMA repo: engine, game, tools, website or infrastructure.

> **This handbook applies in every ROMA repo, not only this one.** Whatever
> repo you are working in, follow these rules. A repo's own `AGENTS.md` can add
> rules or override one for that repo, with the reason; if it says nothing on a
> topic, the handbook rule applies.

This file is the single source of truth for agent instructions in this repo.
`CLAUDE.md` and `GEMINI.md` only import it. Edit this file, never those two.

## Handbook vs About
- **About** ([ROMAGroup/About](https://github.com/ROMAGroup/About)) says *what*
  and *why*: the studio, the game, the team, priorities, decisions, the repo
  list and cross-repo rules.
- **This handbook** says *how*: how to write, test, review, secure and ship
  work in any ROMA repo.
- Never copy content from About into here. Link to it. If the two disagree,
  About wins on what and why, the handbook wins on how; fix the one that is
  wrong.

## Reading order
1. [About/AGENTS.md](https://github.com/ROMAGroup/About/blob/main/AGENTS.md):
   org context, current priorities, hard rules.
2. This file.
3. The pages for your task (table below).
4. The target repo's own `AGENTS.md`. Repo rules win over the handbook for
   that repo only, and must say why they differ.

## Which pages to read
| If you are... | Read |
|---------------|------|
| Doing anything | [standards/security.md](standards/security.md), [standards/git.md](standards/git.md), [standards/code-review.md](standards/code-review.md) |
| Adding or changing a check, CI job, or agent instructions | [standards/speed.md](standards/speed.md) |
| Storing people, teams, roles, permissions, projects or other records | [standards/data-models.md](standards/data-models.md) |
| Writing Rust | [standards/rust.md](standards/rust.md), [standards/testing.md](standards/testing.md) |
| Writing another language | [standards/other-languages.md](standards/other-languages.md), [standards/testing.md](standards/testing.md) |
| Working on the engine | [areas/engine.md](areas/engine.md) |
| Working on the game, its content or assets | [areas/game.md](areas/game.md) |
| Working on tools, apps or sites (Dashboard, SourceControl, Website, AgentEvals) | [areas/tools.md](areas/tools.md) |
| An AI agent, or running agents on ROMA work | [areas/agents.md](areas/agents.md) |
| Running continuous improvement cycles (re-read both at the start of every session and after context compaction) | [improvement/directive.md](improvement/directive.md), [improvement/log.md](improvement/log.md) |
| Touching more than one repo | [About/working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md) |
| Creating or setting up a repo | [standards/repos.md](standards/repos.md), [templates/](templates/) |
| Adding CI | [standards/ci.md](standards/ci.md) |
| Writing docs | [standards/documentation.md](standards/documentation.md) |
| Cutting a release or versioning an interface | [standards/releases.md](standards/releases.md) |

## Rules for every ROMA repo
These apply everywhere. Pages above add detail; none of them relax these.
1. Read About's priorities first. Do not add scope no priority needs. If
   unsure, ask.
2. Never claim something works without running it. Paste the command and its
   result in the PR.
3. If a check fails, fix the cause. Never skip, weaken or delete a test to get
   green.
4. All ROMA repos are public. Never commit secrets, credentials, real studio
   data or private game details. See [security.md](standards/security.md).
5. One task, one branch, one pull request, in one repo. After the PR merges,
   delete its branch. See [git.md](standards/git.md).
6. Agents merge their own PRs: no asking Pranav, no human review
   (About's AGENTS.md, Pranav, 2026-12-12). Always **Squash and merge**, never a merge commit or rebase. First review
   the branch's changes against the current `main` and fix any conflicts or
   problems; then squash-merge; then delete the branch. Details:
   [code-review.md](standards/code-review.md#merging).
7. Big decisions go in
   [About/decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md),
   not in code comments or here.
8. `TODO(Pranav)` marks a decision only Pranav can make. Never fill one with a
   guess. Follow the stated default if there is one, otherwise ask.

## Layout
| Path | What goes there |
|------|-----------------|
| `standards/` | Rules that apply to every repo: language, testing, review, Git, security, CI, docs, releases, repo setup, data models. |
| `areas/` | Extra rules for one kind of work: engine, game, tools, agents. |
| `templates/` | Files to copy into repos: `AGENTS.md`, PR template, `INTERFACES.md`, `dependabot.yml`. |
| `improvement/` | The standing improvement directive and the running log of cycles. |
| `tools/check.py` | Checks this handbook: links resolve, every page is reachable, agent files are correct. |
| `tools/repo_standard.py` | Checks any ROMA repo against [repos.md](standards/repos.md). Every repo's CI runs it through `.github/workflows/repo-standard.yml`. |
| `tools/ci_budget.py` | Fails a CI run whose jobs got too slow ([speed.md](standards/speed.md)). Repos run it through `.github/workflows/ci-budget.yml`. |

## Keeping this handbook updated
- A rule belongs here if it applies to more than one repo. One-repo rules go in
  that repo's `AGENTS.md`. Facts about ROMA go in About.
- Change a rule only when Pranav asks for it, by PR, with the reason in the
  description. The agent then self-merges it like any other PR.
- Every page: a one-line purpose, rules as short bullets, then a
  "Decided by Pranav" list for open `TODO(Pranav)` items. Fits on a screen or
  two. Write rules, not essays.
- When Pranav decides a TODO, replace it with the rule and delete the TODO.
- When a rule changes, update every page that mentions it in the same PR.
- Add a page only when a real rule needs a home. Link it from the table above.
- Run `python3 tools/check.py` before every PR, and
  `python3 -m unittest discover -s tools` after changing a tool. CI runs both.
