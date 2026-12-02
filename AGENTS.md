# DevelopmentHandbook

How to work on ROMA. Every developer, human or AI, reads this before changing
any ROMA repo: engine, game, tools, website or infrastructure.

This file is the single source of truth for agent instructions in this repo.
`CLAUDE.md` and `GEMINI.md` only import it. Edit this file, never those two.

## Handbook vs About
- **About** ([ROMAGroup/About](https://github.com/ROMAGroup/About)) says *what*
  and *why*: the studio, the game, the team, priorities, decisions, repo list.
  Read its [AGENTS.md](https://github.com/ROMAGroup/About/blob/main/AGENTS.md)
  first.
- **This handbook** says *how*: coding standards, review, testing, Git.
- Never copy content from About into here. Link to it.

## Reading order
1. [About/AGENTS.md](https://github.com/ROMAGroup/About/blob/main/AGENTS.md):
   org context and current priorities.
2. This file.
3. The standards for the work you are doing (table below).
4. The target repo's own `AGENTS.md`. Repo rules win over the handbook for
   that repo only, and should say why they differ.

## Layout
| Path | What goes there |
|------|-----------------|
| [standards/rust.md](standards/rust.md) | Rust conventions. Rust is the default language. |
| [standards/testing.md](standards/testing.md) | What to test and how to run it. |
| [standards/code-review.md](standards/code-review.md) | Opening and reviewing pull requests. |
| [standards/git.md](standards/git.md) | Branches, commits, merging. |
| [standards/repos.md](standards/repos.md) | Per-repo setup and how each repo links back here. |

Add a file only when a real rule needs a home. No empty placeholders.

## Rules for every ROMA repo
- Read About's priorities first. Do not add scope no priority needs. If unsure,
  ask.
- Never claim something works without running it. Paste the command and its
  result in the PR.
- If a check fails, fix the cause. Never skip, weaken or delete a test to get
  green.
- Never commit secrets, API keys or credentials.
- Big decisions go in
  [About/decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md),
  not in code comments or here.

## Keeping this handbook updated
- A rule belongs here if it applies to more than one repo. One-repo rules go in
  that repo's `AGENTS.md`.
- Change a rule by PR, with the reason in the description. Pranav approves
  handbook changes until [team.md](https://github.com/ROMAGroup/About/blob/main/team.md)
  says otherwise.
- `TODO(Pranav)` marks a gap only Pranav can fill. Agents must not fill these
  with guesses; ask instead.
- Write rules, not essays. Each file should fit on a screen or two.
- When a rule changes, update every file that mentions it in the same PR.
