# Repos

About has the list of repos and what each is for
([repos.md](https://github.com/ROMAGroup/About/blob/main/repos.md)) and the
rules for work across them
([working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md)).

## Every ROMA repo has
| File | Purpose | Template |
|------|---------|----------|
| `README.md` | What it is, for people. | |
| `AGENTS.md` | What it does, build and test commands, repo-specific rules. | [templates/AGENTS.md](../templates/AGENTS.md) |
| `CLAUDE.md` | Exactly `@AGENTS.md`. | |
| `GEMINI.md` | Exactly the line `<!-- Do not edit. All agent instructions live in AGENTS.md. -->` then `@./AGENTS.md`. | |
| `LICENSE` | See [security.md](security.md#dependencies-and-licences). | |
| `.gitignore` | Build output, editor files, `.env`. | |
| `.github/pull_request_template.md` | PR checklist. | [templates/pull_request_template.md](../templates/pull_request_template.md) |
| `.github/workflows/review-gate.yml` | Every repo: every PR needs a recorded review pass. Copy [the template](../templates/workflows/review-gate.yml). | [review-before-merge.md](review-before-merge.md) |
| `.github/workflows/ci.yml` | Once the repo has code. Every repo, code or not, runs the shared repo-standard job. | [ci.md](ci.md) |
| `.github/dependabot.yml` | Once the repo has a workflow or dependencies. | [templates/dependabot.yml](../templates/dependabot.yml) |
| `INTERFACES.md` | Only if another repo reads its output. | [templates/INTERFACES.md](../templates/INTERFACES.md) |

`AGENTS.md` is the only place for agent instructions; the other agent files
import it, so every provider's agent sees the same rules. What goes in it, and
how big it may be: [speed.md](speed.md#instructions-are-a-cost-too).

## Creating a new repo
A game repo also starts from [templates/game/](../templates/game/); see
[areas/game-start.md](../areas/game-start.md).

1. Ask the studio lead first. New repos are a big decision (About's
   [decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md)).
2. Create it under ROMAGroup with the files above. In its settings, allow
   only squash merging and turn on "Automatically delete head branches".
   Protect `main` with a rule nobody can bypass, admins included: a pull
   request with 0 approvals, the status `review-gate` (source: GitHub
   Actions) and the repo's CI checks; no force pushes, no deletion. Turn on
   private vulnerability reporting, secret scanning, push protection and
   Dependabot.
3. Add it to About's `repos.md` in a PR to About.

## Reference
[AgentEvals](https://github.com/ROMAGroup/AgentEvals) is the most complete
example of a repo set up this way.
