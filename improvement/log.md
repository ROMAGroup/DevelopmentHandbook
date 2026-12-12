# Improvement log

One entry per cycle, newest first, under the
[continuous improvement directive](directive.md). Each entry: repo, what
changed and why, baseline and result with numbers, tests run, what did not
improve or failed, and what is next. Details live in the repo's own docs and
PRs; link them. Keep entries short.

## Next up
- SourceControl: finish cycle 1 (red-team findings, then merge), then the
  vault's lock (same OS-lock fix), then `sc push` honouring freezes on
  unprotected branches, then BUILD.md sections 12 (rollback detection) and
  9 (fork detection).
- Dashboard and AgentEvals after that, per About's priorities.

## Open problems
- SourceControl: lock waiters poll with no queue (threat T82, Partly).
- SourceControl: a landing that merges walks both histories under the
  remote's lock; generation numbers would bound it. Not measured at scale.
- This cloud session cannot reach Pranav's PC (the ROMATechnicalities
  folder is not offered to cloud sessions); all work runs in the cloud.

## 2026-12-12 · SourceControl · cycle 1: many agents at once
- Branch `claude/agents-land` (PR pending red team). BUILD.md section 1.
- Baseline: 100 agents landing on `main` with pull, merge, push and retry:
  10,046 ms, 10 landings/s, slowest agent 10,041 ms (release, 4-core cloud
  container). Before that they failed outright with `Locked`.
- Change: `sc land` (the shared repository merges under its own lock), an
  OS repository lock that crashed commands cannot leave held (format 3).
- Result: 320 ms, 312 landings/s, slowest agent 312 ms. 100/100 landed,
  nothing lost. Test time for the scenario 41 s -> 2 s.
- Found and fixed on the way: a tree with `x`, `x.txt` and `x/y` reached the
  remote and broke every clone; commits now refuse `Notes` next to `notes/`.
- Tests: 12 new in `tests/agents.rs`; `cargo xtask check` and `audit` pass.
- Did not improve: `status` with nothing changed is about 0.2 ms (5%)
  slower from the stricter path check. Disk-heavy benchmarks vary 300 to
  800 ms run to run on this machine, so small changes there are noise.
- Failed experiment: none; the first fix (waiting lock alone) worked but
  only reached 5 to 7.5 landings/s because of retry storms, which led to
  `sc land`.
