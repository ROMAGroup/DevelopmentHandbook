# AI agents

For whoever runs agents on ROMA work, or writes instructions for them. How an
agent works is in [AGENTS.md](../AGENTS.md).

## Running agents
- One agent, one task, one branch. Parallel sessions take different repos or
  different files; message another session only when your work depends on its.
- Give it the goal, the reason and the limits, and leave the method to it.
- Reviews run in a subagent with fresh context, and a repo's red team in a
  session that didn't write the code, so that neither shares the author's view.
  An agent that can't start a session asks for one in its report.
- Prompts off only in a VM, container or throwaway account, and never with
  production credentials.
- What exists only in a container is lost with it: push before a session ends.

## Writing instructions
- One file per repo, `AGENTS.md`; the providers' own files import it
  ([repos.md](../standards/repos.md)). What goes in:
  [speed.md](../standards/speed.md#instructions-are-a-cost-too).
- Say what is wanted and why. A reason lets an agent handle the case you didn't
  think of; a step list only covers the one you did.
- An ask-first rule names the action. A vague one stops routine work.
- A rule that has to hold every time belongs in a tool or a check.
- When agents keep making the same mistake, fix the instruction or the check,
  not only the code. When a new model arrives, fit them all to it:
  [model-upgrade.md](../improvement/model-upgrade.md).
- Shared skills are used as instructions only. Never install a skill's hooks or
  run its binaries in a ROMA checkout without reviewing them first.

## Choosing one
[AgentEvals](https://github.com/ROMAGroup/AgentEvals) measures agents, models
and workflows on ROMA's own work. Check its results before standardising on
one; with none, say "not measured".

## Open decisions
- Which agents and models are approved. No default; Claude Code, Codex CLI and
  Gemini CLI are in use.
