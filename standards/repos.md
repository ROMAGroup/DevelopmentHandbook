# Repos

The list of ROMA repos and their purposes lives in About's
[repos.md](https://github.com/ROMAGroup/About/blob/main/repos.md). Rules for
work across repos live in
[working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md).
Do not copy either here.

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
| `.github/workflows/review-gate.yml` | Every repo: large PRs wait for the independent AI reviewer. Copy [the template](../templates/workflows/review-gate.yml). | [review-before-merge.md](review-before-merge.md) |
| `.github/workflows/ci.yml` | Once the repo has code. Every repo, code or not, runs the shared repo-standard job. | [ci.md](ci.md) |
| `.github/dependabot.yml` | Once the repo has a workflow or dependencies. | [templates/dependabot.yml](../templates/dependabot.yml) |
| `INTERFACES.md` | Only if another repo reads its output. | [templates/INTERFACES.md](../templates/INTERFACES.md) |

`AGENTS.md` is the single source of truth for agent instructions. Other agent
files only import it, so every agent sees the same rules. Keep it under the
size budget in [speed.md](speed.md); move detail to linked docs.

## Creating a new repo
A game repo also starts from [templates/game/](../templates/game/); see
[areas/game-start.md](../areas/game-start.md).

1. Ask the studio lead first. New repos are a big decision (About's
   [decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md)).
2. Create it under ROMAGroup with the files above, and turn on
   "Automatically delete head branches" in its settings.
3. Add it to About's `repos.md` in a PR to About.

## Reference
[AgentEvals](https://github.com/ROMAGroup/AgentEvals) is the most complete
example of a repo set up this way.
