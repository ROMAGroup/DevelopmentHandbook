# Documentation

What every repo documents, where, and how to write it.

- Every repo has `README.md` (for people), `AGENTS.md` (for agents, see
  [repos.md](repos.md)) and, if other repos read its output, `INTERFACES.md`.
- Docs say how to build, run and test with exact commands. Check them by
  running them.
- Update docs in the same PR as the change they describe.
- Design reasoning goes in the repo's `docs/design.md`. Studio-wide decisions
  go in About's
  [decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md).
- Comments explain why, not what. Don't record decisions in comments.
- Write short, plain sentences. Prefer a table or list over a paragraph.
- Use Markdown. Link to the source of truth instead of copying it.
- Mark gaps with `TODO(<owner>)` naming who must fill them
  ([decisions.md](decisions.md#marking-an-open-question)).
- Write for the team: name roles ("the studio lead", "the owner"), not
  people, and say "locally" rather than naming anyone's machine or folder.
- Docs for people (`README.md`, guides) explain; docs for agents
  (`AGENTS.md`) instruct. Keep `AGENTS.md` to commands and rules and link
  the rest ([speed.md](speed.md#instructions-are-a-cost-too)).
