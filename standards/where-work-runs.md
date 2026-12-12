# Where work runs

Cloud by default; local only for what the cloud cannot test. Applies to
every ROMA repo, for people and agents.

## Cloud by default
- Agents work in their cloud session or container: read, build, test, open
  the PR and merge it there.
- People may work anywhere, but every change still reaches `main` through a
  PR with green CI.

## Local when the test needs a real machine
Some checks cannot run in a cloud container: a desktop or phone UI you have
to click through, a real OS feature (file locks, permissions, a GPU, audio,
a controller), timing that a shared runner distorts, or anything a person
must look at or feel. For those:
1. **Pull the latest** from the repo into a local working copy. Start from
   current `main` or the task's branch, never a stale copy.
2. **Test locally.** Run the repo's check command first, then the local or
   interaction test. Write down what you ran and what you saw.
3. **Edit locally too.** Make the fixes where you test, instead of bouncing
   each change between cloud and local machine; that wastes time and tokens.
4. **Push** the branch when done. The PR then follows the usual rules: CI
   green, self-review, squash-merge, delete the branch.

## Rules
- The repo is the only hand-off between cloud and local. Never copy files
  between them by hand, and never leave work only on one machine.
- A local machine's paths, user names, host names and hardware stay out of
  the repo, PRs and logs; say "tested locally on Windows 11" not a path.
- Put what was tested locally, and how, under "How it was tested" in the PR,
  with output or screenshots.
- If no local machine can be reached, say so in the PR (and the
  [improvement log](../improvement/log.md) if under the directive), mark
  the untested part "not tested", and carry on with work that does not
  need it. Never claim it works.
- Agents with permission prompts off run only inside a VM, container or
  throwaway account, locally too ([security.md](security.md)).

## Open decisions
- Which local machines and operating systems the studio tests on. Default:
  whatever local machine a team member offers; name the OS in the PR.
