# Improvement log

One entry per cycle, newest first, under the
[continuous improvement directive](directive.md). Each entry: repo, what
changed and why, baseline and result with numbers, tests run, what did not
improve or failed, and what is next. Details live in the repo's own docs and
PRs; link them. Keep entries short.

## Next up
- SourceControl: a Windows CI job (lock and vault code differ by OS and
  CI is Linux only; the vault rotation fix RV-17 has never run on
  Windows). Then a commit-graph index with generation numbers (RA-8,
  T92); BUILD.md sections 12 (rollback detection) and 9 (fork detection).
- Another agent works in SourceControl too (Git bridge, #13): check open
  PRs before each cycle and keep to different files.
- Dashboard and AgentEvals after that, per About's priorities.

## Open problems
- SourceControl: lock waiters poll with no queue (threat T82, Partly).
- SourceControl: landing time grows with history under the remote's lock
  (T92, RA-8): a fast-forward landing takes 2.7 ms at 5 commits and 31 ms
  at 1,500. Needs a commit-graph index; tests `agents::t90_*` and
  `redteam_agents::ra_8_*` are ignored until then.
- SourceControl: anyone who can open the remote's `.sc/lock` can stall
  every writer (T94); waits for the server.
- SourceControl: a lock file deleted while held gives two holders (T101,
  RV-9); waiters are protected, holders cannot notice on every OS.
- SourceControl: nothing has been run on Windows or macOS in CI.
- Cloud sessions so far could not reach a local machine for local testing;
  all work ran in the cloud ([where-work-runs.md](../standards/where-work-runs.md)).

## 2026-12-12 · SourceControl · cycle 3: the vault's lock
- Merged: SourceControl PR #14. Vault format 3.
- Before: a crashed writer left `index.lock` and every private-file
  commit failed until a person deleted it; a second writer failed at once.
- Change: shared `lockfile.rs` (OS lock, plain files only); the vault's
  lock moved beside the vault (`<vault>.lock`) so rotation renames a
  directory with nothing open in it (Windows).
- Red team: 7 confirmed, fixed except RV-9 (partly, named reason). RV-1
  (a writer racing a rotation left junk objects) was older than this
  change.
- Did not improve: test step 25 s -> 42 s from timing-based vault tests.
  Not run on Windows.

## 2026-12-12 · SourceControl · cycle 2: freezes at the remote
- Merged: SourceControl PR #11. A plain `sc push` could move a frozen
  branch that was not protected (found in cycle 1's audit).
- Failed first attempt: a separate freeze rule. The red team found 4 high
  issues (self-approval, merge content not bound to the approval,
  reusable approvals). Lesson: reuse `judge` / `approval_problem`, never
  copy part of a governance check.
- Also fixed: an approval given after a commit was pushed never reached
  the remote.

## 2026-12-12 · SourceControl · cycle 1: many agents at once
- Merged: SourceControl PR #10 (squash 671428f). BUILD.md section 1.
- Baseline: 100 agents landing on `main` with pull, merge, push and retry:
  10,046 ms, 10 landings/s, slowest agent 10,041 ms (release, 4-core cloud
  container). Before that they failed outright with `Locked`.
- Change: `sc land` (the shared repository merges under its own lock), an
  OS repository lock that crashed commands cannot leave held (format 3).
- Result: 320 ms, 312 landings/s, slowest agent 312 ms. 100/100 landed,
  nothing lost. Test time for the scenario 41 s -> 2 s.
- Found and fixed on the way: a tree with `x`, `x.txt` and `x/y` reached the
  remote and broke every clone; commits now refuse `Notes` next to `notes/`.
- Tests: 15 in `tests/agents.rs`, 18 red-team tests in
  `tests/redteam_agents.rs`; `cargo xtask check`, `redteam` and `audit`
  pass; CI green on main.
- Red team (separate session, sonnet): 9 confirmed. Fixed RA-1 (landing on
  a checked-out branch), RA-2 (.sc- changes by fast-forward), RA-3/4/4b
  (byte-index slicing panic and misses), RA-5 (Unicode NFC twins), RA-6
  (lock-wait overflow), RA-7 (old lost-update race in `merge`), RA-20.
  RA-8 not fixed, named reason above.
- Did not improve: `status` with nothing changed is about 0.2 ms (5%)
  slower from the stricter path check. Disk-heavy benchmarks vary 300 to
  800 ms run to run on this machine, so small changes there are noise.
- Failed experiment: none; the first fix (waiting lock alone) worked but
  only reached 5 to 7.5 landings/s because of retry storms, which led to
  `sc land`.
