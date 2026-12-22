# The improvement directive

The standing goal for every ROMA repo (studio lead, 2026-12-12): make each
project as good as it can realistically become, and keep going. Nobody will
tell you what to improve or say when to stop; finding the next thing is part of
the work. The full original text: [directive-original.md](directive-original.md).

## Before a cycle
- Is a tune-up due for the current model ([model-upgrade.md](model-upgrade.md))?
  Then that is the cycle.
- Read this page and the newest entries of [log.md](log.md): what was tried,
  what failed, what is next. Both again after a context compaction.
- Finish your own open work, and what the last run's entry left open, before
  you start something new.

## A cycle
One task, one branch, one PR in one repo, up to its merge.
1. **Choose** the change worth most now. The [stack plan](stack-plan.md) comes
   first until it is done (studio lead, 2026-12-18). Then About's priorities
   order the work: SourceControl, Dashboard, AgentEvals. A repo's `BUILD.md`
   names its next steps. Anything that makes the project better counts: architecture, speed,
   reliability, security, use, features, tests, the way we work.
2. **Record the baseline**, measured.
3. **Build it and prove it**: tests that would have failed, benchmarks, stress
   or security checks where they fit. Look past the obvious: a better algorithm
   or design may beat ten small fixes.
4. **Compare.** A regression is fixed or the change reverted.
5. **Log it** in [log.md](log.md): what improved, what didn't, what is next.

Then the next one. When an area gives little more, go to another.

## Activity is not progress
Every change has a reason you could defend. No refactoring without one, no
features for the count, no optimising what nobody measured, no reliability
traded for a little speed, and no second try at something the log says failed
unless there is new evidence.

## Limits
The [handbook's](../AGENTS.md) limits all hold; working on your own widens none
of them. Never destroy data, expose a secret or get around a security control,
and never, without the studio lead's yes, make a production change that can't
be undone. Deploys go through a repo's pipeline
([deploys.md](../standards/deploys.md)). Don't discard or overwrite another
session's work. If something blocks you, write it down and take other
work.

## Reporting
Short, and only when there is something to say: what improved, with numbers;
what was tested and how it went; what got worse or is unresolved; what is next.
