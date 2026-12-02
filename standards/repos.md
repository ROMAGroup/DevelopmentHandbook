# Repos

The list of ROMA repos and what each is for lives in
[About/repos.md](https://github.com/ROMAGroup/About/blob/main/repos.md). Do not
copy it here.

## Setting up a repo
Every ROMA repo has:
- `AGENTS.md`: what the repo does, how to build and test it, and repo-specific
  rules. It links to About and to this handbook.
- `CLAUDE.md` containing only `@AGENTS.md`.
- `GEMINI.md` containing only `@./AGENTS.md`.
- A `README.md` for humans.

Minimal `AGENTS.md`:

```markdown
# <Repo name>
<One paragraph: what this repo does.>

Org context: https://github.com/ROMAGroup/About/blob/main/AGENTS.md
How to work: https://github.com/ROMAGroup/DevelopmentHandbook/blob/main/AGENTS.md

## Build and test
<Exact commands.>

## Repo-specific rules
<Only rules that differ from the handbook, with the reason.>
```

See [AgentEvals](https://github.com/ROMAGroup/AgentEvals) for a full example.
