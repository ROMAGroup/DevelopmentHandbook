# Improvement log

One entry per cycle, newest first, under the
[continuous improvement directive](directive.md). Each entry: repo, what
changed and why, baseline and result with numbers, tests run, what did not
improve or failed, and what is next. Details live in the repo's own docs and
PRs; link them. Keep entries short.

## 2026-12-21 · All · Flutter app started, no Python files in SourceControl
- Run: improvement run (8:07 PM), session_01DUMY7r5zo4mFX7hMXfHPAe.
- Issues: none new came in; filed SourceControl #91 and #93.
  Dashboard #56 and #57 fixed and closed.
- Whole-system pass: every repo's local checks, tests and repo-standard
  pass, with SourceControl #87's flaky test passing this time.
- SourceControl #89: Flutter `app/` with one screen, Changes, readable and
  drivable by agents. 25 tests, some against a real `sc`. Review found
  that a relative `--sc` ran a program from the repo being viewed; fixed.
- Dashboard #60: the three layout problems, and a CI job that opens every
  guide page in Chromium, Firefox and WebKit (about 200 s of its 300 s
  budget). Its new check found three more cut-off tables; fixed.
- SourceControl #90: `measure.py` is now Rust (`ui/bench`), and CI fails
  on Python files. Old against new: idle 14.94 and 14.79 MB, CPU per
  frame 2.24 and 2.47 ms.
- AgentEvals #321: `check` in Rust. 93 parity runs identical, 11
  sabotages, two caught only after adding tests. It starts in 1.5 ms
  against 124 ms; a full `check --all` is no faster (about 10.5 s both).
  Its independent review found two bugs, fixed: a relative root failed a
  healthy repo, and `check --` ran where Python refuses.
- Windows went red on SourceControl's `main` after #89, and #90 merged
  before that was noticed, against that repo's rule. Three causes:
  runner load (a 20 s limit; #91); a real bug, where changing a vault's
  keys fails if someone is reading the vault; and a test from #90 that
  broke on CRLF, hidden because the step before it failed. The review of
  this entry found the third.
- SourceControl #92 fixes the last two, with a test for each of the three
  renames that fails on Windows without its fix. Its separate security
  review sent it back twice: the roll-back had no test, then the new test
  could fail by chance on a busy runner. That review also measured #91's
  limit failing in 6 of 42 Windows runs of `main`, so `main` can still go
  red there by chance, and found that readers open during a key change get
  a false tampering error (#93).
- Not tested: the Flutter app as a desktop program, on Windows or with a
  screen reader; scui's own benchmark window; JunkMaxxer's Lean proofs and
  container tests; macOS (paused).
- Next: SourceControl #91 and #93; Flutter platform folders and lazy rows;
  `check` in CI from the Rust binary; Dashboard's `no-python.sh` passes
  when git lists no files; its guide pictures hold clock times, so every
  retake differs by a few pixels and leaves a `bot/guide-screenshots`
  branch.

## 2026-12-21 · Rivet · schema changes deploy without a hand run
- Run: studio lead's request, session_01DUMY7pnu85mFGeZML8pe4s.
- Found: automatic deploys were refused because the running commit was
  unknown, which hand-started deploy 17 fixed. After that, every schema
  change would still have needed a snapshot and a hand run.
- Change: Rivet #38. The pipeline snapshots the volume, waits until Fly
  reports it finished, then deploys. deploys.md says so for every pipeline.
- Result: deploy 19 took its snapshot in 82 s and went live healthy. Its
  pipeline step took 4 min 13 s, against 2 min 39 s for deploy 18 without
  one. One run each.
- Review sent it back twice: a reverted migration would have deployed
  itself and crashed the app, and SQL holding "];" hid later migrations.
- Not tested: a real schema change through it, and restoring a snapshot.

## 2026-12-21 · All · every repo points to Rivet and the self-run review
- Run: studio lead's request, session_01DUMY7qjM5SWVmBm2gLHvaf.
- Found: the merging rules in the `AGENTS.md` of Dashboard, SourceControl,
  AgentEvals and Website left out the recorded review and `merge_pr.py`;
  the first two said to merge once CI is green. None of the four, nor Driftlight or JunkMaxxer, named
  Rivet. Rivet's README and About said Rivet was unhosted and at milestone 1.
- Change: a short pointer to rivet.md and review-before-merge.md in the
  template, and one PR per repo that puts it in `AGENTS.md` in place of the
  old merging text (AgentEvals' goes last: its branch holds the reviews).
- Checked: the install and passport steps in rivet.md, on JunkMaxxer.
  RivetGA posted a passport on the latest PRs of the 8 repos that had one
  since 2026-12-18, and on Website's and RivetWebsite's new ones. The
  hosted copy still runs milestone 1.
- Review found a gap in Rivet: a pending `review-gate` status counts as
  running CI, so CI results miss the passport until the review is done.
- Not done: Go and Dart support in Rivet; no milestone asks for it.

## 2026-12-21 · Handbook · agents review and merge their own PRs
- Run: studio lead's request, session_01DUMY7r9inJUCy8gEfgB8wd.
- Change: the author session runs its PR's review with a fresh subagent.
  `review_gate.py` counts its pass only when the record says
  `same-session`, and never over another session's changes-requested.
- Also: a clean merge of `main` into a Dependabot PR no longer adds an
  author. SourceControl #75 and Dashboard #49 and #50 had a pass and still
  read "no author session"; the new check, run read-only, says pass.
- `merge_pr.py` is now the only way to merge. New refusals: a required
  check that hasn't started, a head none of the repo's own checks passed
  on, and a gate that says no when asked again at merge time.
- Its last independent review (AgentEvals #297) found four holes, fixed
  with a test each: an amend or rebase let an own pass clear a refusal, a
  mislabelled refusal could be cleared, and the last two refusals above.
- Found: agents act as an admin, and SourceControl, Dashboard, AgentEvals,
  the handbook, About and Website exempt admins from their branch rules;
  Driftlight and JunkMaxxer have no rules. Those are repo settings, left to
  the studio lead.
- Not measured: whether same-session reviews miss more. AgentEvals records
  carry the kind, so defects found after merge can be compared.

## 2026-12-21 · All · Rust `defects`, guide pictures, stuck Dependabot PRs
- Run: improvement run (10:07 AM), session_01DUMY7rsYyFGH6HzaHgXJUd; the
  2026-12-20 run was skipped (usage limit), and this one stopped at the
  limit and resumed in the afternoon.
- Issues: none new since 2026-12-18. Filed SourceControl #87 (a 2 s
  wall-clock bound in a linear-time red-team test fails under a parallel
  debug run; the test is unchanged, per that repo's rule), Dashboard #56
  (three UI problems from #54's review) and #57 (Playwright scripts never
  run before merge, from #50's review).
- Whole-system pass: every repo's checks, tests and repo-standard pass,
  but for that one SourceControl test (2.38 s against 2 s; 2.3 s alone).
- Stack cycle: AgentEvals #289 ports `defects` to Rust: 68 parity runs
  identical on Python 3.12 and 3.13 (11 new over three ledgers); 14
  sabotages each fail parity, 2 only after fixtures were added for them.
  3.4 ms against Python's 139 ms. Waiting for review when this was written.
- Dashboard #54 (merged): the guide pictures the screenshot workflow took
  on 2026-12-19, opened by hand because Actions may not open PRs there.
  Its review's test gap is fixed in #55 (a picture must be a real PNG
  screenshot), waiting for review.
- Dependabot: SourceControl #75 and Dashboard #49 and #50 passed review,
  but the gate stopped treating them as bot-only once main was merged in
  from the shared account. The gate fix is another task's.
- Not done: archiving SourceControl branches `s2ai26` (#73's fix, merged
  as #85) and `ydrmpb` (the Flutter scaffold and PC measurement): this
  session can't push tags or delete others' branches. `ydrmpb` holds the
  start of stack step 3 (`app/`); the next run should open it as a PR.
- Next: `check` and the approvals ledger in Rust, then the CI switch.

## 2026-12-20 · Rivet · milestones 2 to 7, each through independent review
- Built: CI results and pushes (#28, #29), CI checks at risk (#31), why CI
  failed (#32), collisions between open changes (#33), flow timing (#34)
  and an MCP server for agents (#35); deploy script fix (#30).
- Found: every milestone PR got "changes requested" at least once, all
  for real defects: skipped jobs counted as failures, two workflows with
  one job name called flaky, deleted files missed by collision checks,
  the review-gate status counted as CI time. Most review rounds also
  named rules no test caught; breaking each rule on purpose before
  review found the same kind of gap the reviewer would.
- Deploy: automatic deploys refuse because the running commit is unknown
  (the first deploy was by hand, with no commit label on its image), and
  migrations 4 to 6 would need the same run. The studio lead's hand run
  with migrations=yes labels the image; after it, only schema changes
  wait for a hand run.
- Change: [rivet.md](../standards/rivet.md) names the new check run
  sections and the MCP and flow commands.

## 2026-12-19 · All · Rust selftest, #73 opened, Dashboard follow-ups
- Run: improvement run (10:07 AM), session_01DUMY7okcBS7cuVHvm4XfZE.
- Issues: none new since 2026-12-18; all 11 open are labelled.
- Finished: AgentEvals #196 (Rust `list` and `report`) had a pass and
  green checks; merged `main` in and it merged. Its post-merge review
  found the README's list of differences incomplete; fixed in #250.
- Stack cycle: AgentEvals #255 ports `selftest` to Rust (eval packages,
  integrity checks, both graders). Baseline: Python only. Result: 57
  parity runs identical to Python (17 new selftest runs, fixtures for
  each way a selftest fails); 7 sabotages each fail a test. Not faster:
  1.24 to 1.55 s Python, 1.30 to 1.39 s Rust on the 5 evals, nearly all
  of it the graders. Waiting for review when this was written.
- SourceControl #85 (merged): the #73 fix from 2026-12-18, `main` merged
  in; `cargo xtask check` and `redteam` pass.
- Dashboard #53 (merged): the three follow-ups from #52's review (tests for the
  demo data and the line under an install, demo ids without names), then
  the three from #53's own review (id shape, guide ids, the guide job
  re-runs on a label). Firefox and Safari still not tested.
- Not done: SourceControl's `measure.py` port; the Flutter thread owns
  `ui/` measurement now that the studio lead kept Flutter.
- Next: `check` and the CI switch in Rust (stack step 2), then the
  handbook's `tools/*.py`.

## 2026-12-18 · Dashboard · SourceControl analysis: product, instances, servers
- Run: studio lead's request (12:34 PM), session_01DUMY7qJNQTpmMfqBTT57DH.
- Change: Dashboard #51 (counts-only snapshots from each working copy and
  server, judged and rolled up into a product view; migration 0009;
  `dashboard-report sc`; docs/sourcecontrol.md) and #52 (the SourceControl
  tab, demo data, a guide section with two pictures). Squash 7dfb3ce and
  0eefb13.
- Review: #51 changes requested once (a person's name reached signed-out
  readers; no revoked-token test), fixed with two tests. #52 passed with
  three follow-ups, done in Dashboard #53 on 2026-12-19.
- Browser check only through the Guide screenshots workflow (light, dark,
  desktop, phone). Firefox and Safari not tested.
- Not measured yet: request and error rates, backups and TLS need
  SourceControl's network server; Windows disk space isn't read.

## 2026-12-18 · Handbook and SourceControl · a gate that failed open, #73
- Run: improvement run (10:07 AM), session_01DUMY7p2HVUPRbMgTRUk5iy;
  stopped early at the studio lead's request.
- Handbook #77: `review-gate` stays pending when a PR names no author
  session (#76: the gate counted the author's own pass). Tools tests 148
  to 156.
- SourceControl #73 fix written and red-teamed (3 findings: 2 fixed, 1
  filed as #84), PR not opened before the stop; opened as #85 on
  2026-12-19. Three issues labelled.
- Separately, on the studio lead's PC (session_01DUMY7pKbJHxkB8DnEUoQJT):
  branch cleanup for the one-branch rule, 84 branches tagged
  `archive/<branch>` and deleted; branches of open PRs and work in
  progress kept.

## 2026-12-18 · SourceControl · audits on landing
- Run: session_01DUMY7qvptw45RHZwgVYkFW (red teams and audits work).
- SourceControl #81 (merged 16:54Z): `sc verify` runs the audits a
  branch's rules name; a finding at the block level needs a person's
  approval before the change lands on a protected branch. Five review
  rounds (R81-1 to R81-5), each fixed with tests.

## 2026-12-18 · SourceControl · links inside the repository, one-line C# tests
- Run: session_01DUMY7oniRWaM2RFSxV2xdK (with the Driftlight process
  review).
- SourceControl #79 (merged 07:23Z): `sc why` and `sc rules` read paths
  through links inside the repository and refuse paths outside it (T137).
- SourceControl #83 (merged 15:11Z): `sc integrity` reads a one-line C#
  test past its bracket markers, so hiding it blocks.

## 2026-12-18 · Rivet and handbook · put Rivet to use before it is hosted
- Found: Rivet builds, its 50 test groups and deploy-pipeline tests pass,
  and it has no open PRs or issues. RivetGA started posting "Rivet:
  Change Passport" check runs on Rivet and handbook PRs today; automatic
  deploys wait on the studio lead's GitHub setup (Rivet docs/fly.md).
  `rivet passport --help` failed with "needs a value" (fix in Rivet
  #27, not merged when this was written).
- Measured: the passport on each ROMA repo's last merge takes 0.15 to
  0.21 s; `cargo install` from GitHub takes about a minute.
- Change: [rivet.md](../standards/rivet.md): agents run the passport
  before every PR and in review, and run the tests it lists.
  [code-review.md](../standards/code-review.md) points to it.
- Not done: a passport CI job. It would only print, which
  [speed.md](../standards/speed.md) rules out; open decision in rivet.md.

## 2026-12-18 · Driftlight and handbook · process review after "Driftlight is buggy"
- Found: Driftlight #11's description said blocks can't go on a spawn; the
  code deleted them on respawn instead, so blocks vanished (fixed, #18).
  The material check missed it for 14 merges because bots never place;
  random-button matches now press every button (#19). Bots stalled in 63
  of 200 matches, a warning nobody acted on; fixed and made a failure (#20).
- Found: 51 SourceControl and 28 Rivet branches, most squash-merged and
  never deleted; 8 reviewer branches hold tests that never reached `main`.
- Change: [defect-follow-through.md](../standards/defect-follow-through.md),
  branch hygiene in [git.md](../standards/git.md#branch-hygiene) with
  `tools/branch_hygiene.py`, playtest rules in
  [game-ship.md](../areas/game-ship.md).

## 2026-12-18 · All · stack decision recorded, migration planned
- Run: studio lead's request, session_01DUMY7oR3vtF3B8JBBaAkCs.
- Change: [stack-plan.md](stack-plan.md) and
  [agent-operable-ui.md](../standards/agent-operable-ui.md); About #23.
- Baseline: AgentEvals `python3 -m harness list` 81 ms, `report` 90 ms
  (median of 20). First Rust commands start in about 1 ms.
- Next: the plan's unticked steps, in order.

## 2026-12-18 · Rivet · deploy pipeline: on merge, checked, rolled back
- Run: improvement run (8:12 PM), session_01DUMY7pveCVcerRngDhu2Xt.
- Why: top priority since Rivet #6 to #13 and #15 merged; approved by the
  studio lead 2026-12-14. No open PR or branch had started it.
- Change: Rivet #24. `deploy.yml` runs after CI on `main` and calls
  `deploy/fly/pipeline.sh`: kill switch `RIVET_DEPLOY` (off until the
  studio lead sets it), CI passed on the commit, tip of `main` only, one
  Machine, schema changes by hand only, health checked twice, automatic
  rollback with the previous `fly.toml`. Rules: this PR,
  [standards/deploys.md](../standards/deploys.md); deploy files now need
  the independent reviewer at any size (`review_gate.py`).
- Before: no pipeline. Result: 30 checks against a pretend Fly pass; each
  of 12 guards removed in turn fails a test. Not run against Fly.
- Red team (fresh session): 6 found, all fixed. Worst: a schema change
  with inline SQL passed as unchanged and would have been rolled back onto
  a database the old build refuses.
- Issues: SourceControl #65, #66, #67, #70, #71 labelled bug.
- Waiting on the studio lead: deploy token, `production` environment,
  `RIVET_DEPLOY=on` (Rivet docs/fly.md). Next: a schema check that reads
  the highest migration number instead of comparing text.

## 2026-12-17 · SourceControl · a same-size copy that keeps the old time
- Run: scheduled improvement run (4:12 PM), session_01DUMY7rgzyHpjmtJLY2JHQN.
- Why: audit C2 (high, lost work) was the worst open item no other open
  PR covers (#59 has A1/A3; A4 waits for #59, same file).
- Before: `cp -p`, `rsync -t`, `tar` or `touch -r` over a tracked file
  with the same size was invisible to `status` and `commit`, and `switch`
  then replaced it. Change: SourceControl #64. On Unix the stat cache also
  keeps change time and inode and trusts a file only once both times are
  two seconds older than the listing's start. Windows keeps the old rule
  (no ctime in stable Rust), stated in T60.
- Result: the new test fails on main, passes with the fix; `cargo xtask
  check` passes. Status with nothing changed, 2,000 files: 5.7-6.3 ms
  before, 5.7-6.8 ms after (noise).
- Red team (fresh session): 1 found and fixed (cache dated after hashing,
  so one-second file times hid a same-second edit in a slow status); 6
  refuted. Open: network-server clock skew.
- Issues: SourceControl #60 and #61 labelled bug, linked to #59 and #51.
- Next: A4 once #59 merges, #60 after it, #61 after #51; then B2.

## 2026-12-17 · SourceControl · tests hidden in comments, strings or by a NUL byte
- Run: user request ("Run 1 full on improvement run"), full 4:12 AM kind,
  session_01DUMY7s5re5KsPtFecWwjd6.
- Change: SourceControl #59 (audit A1, A3): a test or assertion moved into
  a comment or string, or a test file made binary by one NUL byte, now
  blocks an agent's commit. Merged 2026-12-18 (squash 8f107cd) after
  eight independent review rounds; the reviews found more ways to hide a
  test (comment prefixes, nested and spliced comments, Kotlin templates),
  each fixed with a pinned test. Left open: SourceControl #65 (a test
  renamed and weakened in a source file only warns).
- Baseline: 10 attack cases, 0 caught. Result: all caught. Replay of five
  repos' history: same blocking findings before and after, so no new false
  blocks. `analyze` on a 691 KB test file: 43-48 ms -> 66-80 ms.
- Red team (fresh session): 9 found, 8 fixed in #59 (the worst: hide a test
  and add a new one so counts stay level). `#ifdef SOME_MACRO` and Swift
  XCTest left open, documented.
- Settled: Git imports keep refusing Windows-invalid names (studio lead,
  "Keep the refusal"; SourceControl #58).
- Daily pass: every repo's checks green together. Issues: none new.
- Next: audit A4, C2, B2.

## 2026-12-17 · SourceControl · audits and red teams on any change
- Run: user request ("run red teams and custom audits on whatever is
  being developed"), session_01DUMY7qvptw45RHZwgVYkFW.
- Change: SourceControl #51: `audit` lines in `.sc-governance` and
  `sc audits <branch>`; built-ins `secrets` and `risky-code`, any command
  as a custom audit (example `docs/audits/debug-leftovers.sh`). Audits
  come from the target branch and run from its copy, the change as data.
  Then `builtin:mutants`, a mutation red team of the change's tests.
- Red teams (separate sessions): audits 17 findings, 12 confirmed, all
  fixed; mutants 10 confirmed, 7 fixed, 3 left for the sandbox (T131).
  Two independent reviews of #51 asked for more script spellings
  (`bash -lc`, `timeout 300`, `cmd /c "..."`); fixed with their tests.
- Tests: `cargo xtask check`, `redteam`, `audit` pass (cargo-audit and
  cargo-deny not installed here; CI runs them).
- Lesson: a reader of shell commands for protection must fail toward
  protecting more: quoted strings and path-like words now count anywhere.
- Next: mutants PR after #51; audits inside `sc verify` so blocking
  findings need a person's approval on protected branches.

## 2026-12-17 · Rivet · #7: serve and worker opening one new database
- Run: improvement run, session_01DUMY7pVw9t2WmmUXqm5xm2 (the 8:12 AM
  run, started by hand after it hit the usage limit).
- Why #7: it is the base of the Rivet stack (#7 to #13, then #15 and the
  deploy pipeline), and the 2026-12-16 review requested changes on all.
- Before: two processes opening a new file could both apply migration
  0001 or fail the WAL switch: 9 of 40 concurrent opens failed; 39 of 40
  for a WAL file with a pending migration.
- Change: migrations read the version and apply in one IMMEDIATE
  transaction; the WAL switch retries for up to 10 s. Merged `main`
  (#6). Copied in the reviewer's coverage tests.
- Result: 0 of 40, and 0 of 300 in a longer run. Removing either half of
  the fix fails a test. fmt, clippy and `cargo test --workspace` pass.
- Waiting: an independent pass on #7 (fired "ROMA review now").
- Issues: none new since 2026-12-16; the 5 open stay labelled.
- Next: #8 to #13 each need `claude/store` merged in and their own
  review fixes; #13 first among them (one request crashes `rivet serve`).

## 2026-12-16 · SourceControl · #46: a damaged cache refuses a clean landing
- Run: scheduled improvement run, session_01DUMY7s78n3qtbHNVhrbQdQ.
- Before: with old commits planted high in the hub's `commit-graph`, the
  fast range took an old agent commit as new; `agent-deny` refused a clean
  `sc land` for good, and `sc evidence` voided a valid approval. Found by
  #36's second review, left open while #43 and #45 were open.
- Change: SourceControl #47. Every governance refusal in `check_merge` and
  every approval problem in `sc evidence` is confirmed with the exact
  range; a mismatch removes the cache. Only refusals pay.
- Tests: the reviewer's test (failed on main) and a new evidence test pass;
  removing either half of the fix fails one. `cargo xtask check` and
  `redteam` pass. Bench not run: no speed claim.
- Waiting: an independent pass on #47 (security code, under 300 lines).
- Also: Handbook #57 (review-now routine, session id rule). Rivet #6 got
  the second review's 2 tests (f7471a7); a third pass was requested.
  Issues: no new ones; labelled the 5 open.
- Next: once #47 merges, the rules-layer consolidation (plan above);
  #43 and #45 have merged, so it can start.

## 2026-12-16 · DevelopmentHandbook · access check from a Duet task
- A Claude Duet task session cloned all 10 ROMA repos, pushed a branch,
  opened and merged this PR (#56) and set up RivetWebsite (RivetWebsite #1).
  Blocked there: org-wide API, GraphQL, Actions settings. Not yet known:
  whether its usage comes from the free Duet credit.

## 2026-12-12 · DevelopmentHandbook · review gate: a merge of main keeps the pass
- Request (the studio lead): fix the gate so that merging `main` into a PR
  no longer voids its review, without making the gate weaker.
- Before: the gate compared patches, context lines included. Any merge of
  `main` that moved text near a PR's change voided the pass: #36 twice,
  #40 once.
- Change: with a clone of the judged repository, the gate merges the
  reviewed commit with the newest `main` commit the head contains (`git
  merge-tree`). The pass holds only if that gives the head's exact tree.
  An extra edit, any conflict resolution, or a later commit resets it.
- Red team (fresh session): 5 holes, all fixed.
  - RG-1 (high): several merge bases hid a `-s ours` merge.
  - RG-2: a retargeted base.
  - RG-3, RG-4: a forced head race or timeout fell back to the weaker
    patch comparison.
  - RG-5: a PR's `.gitattributes` `merge=union`.
  - Plus a missing warning on fallback. 8 attacks were refuted.
- Checked on real history: #36's pass at `da47a40` holds for its later
  clean merge of `main`. #40, #43 and #45 correctly need new passes: each
  has a conflict resolution or fixes since its review.
- Review: by the 2nd Duet, since the gate is the 3rd Duet's approval path.

## 2026-12-12 · SourceControl · decision #44 and the rules-layer plan
- Decisions (the studio lead, 2026-12-12):
  - SourceControl #44: a branch's own rules file **adds to** `main`'s
    rules instead of replacing them (yes).
  - `main`'s own rules file does **not** always need approval to change;
    current behaviour stays (no).
  - With #42 (a branch without a rules file follows `main`), these go into
    the consolidated rules layer below.
- Why consolidate: "which rules bind this commit, and as of when" is worked
  out separately in about nine places: local commit, merge and undo;
  push, land and hub pull; evidence, integrity and branch creation. Every
  red team today found one path that had drifted: RV-3, RH-1, RH-2, RH-15,
  RH-16, and the evidence and integrity gaps in #45.
- Plan (approved), a consolidation, not a rewrite:
  1. Start after SourceControl #40, #43 and #45 merge, so it does not fight
     open PRs.
  2. One rules resolver that every path calls: the rules binding a branch
     at a commit, judged now or as they were. It covers #42 (no file means
     `main`'s) and #44 (an own file adds to `main`'s). No path reads the
     rules file directly.
  3. One answer to "is this the shared repository", used everywhere.
  4. One judge per kind of move (forward, new branch, replacement), shared
     by push, land, hub pull and import.
  5. One parity suite: the same commits through every path, asserting the
     same verdict. Counted measures instead of wall-clock guards where
     possible.
  6. Behaviour identical except the known bugs. Red team, then the review
     gate.
- Next up: SourceControl #40, #43 and #45 need another pass. Their own
  merges of `main` reset the review, because the gate compares patch
  context lines.

## 2026-12-12 · SourceControl · cycle 6: generation numbers (merged)
- Merged: SourceControl #36 (squash 44c4284), after two independent
  passes.
- Before: a fast-forward landing walked the whole history under the
  remote's lock. 44 ms at 6,000 commits, growing with history (T92, RA-8).
- After: about 2 ms at 6,000 commits (the reviewer measured 52.8 -> 3.1 ms).
  A merge landing is 2.5 ms.
- First review: changes requested. One wrong number in the middle of a
  line gave a wrong "no", so the hub refused every fast-forward push.
  - A fix that confirmed every "no" would have put a merge landing back at
    52 ms.
  - The shipped fix confirms a "no" only before refusing a push. `land`
    checks its "no" against the exact merge base it computes anyway.
- Process lessons:
  - Merging a reviewer's failing-test commit put their session among the
    PR's authors, and the gate then refused their pass. Copy the reviewer's
    tests in with a credit line instead of cherry-picking.
  - After a pass, merging `main` can still need a new pass: the gate
    compares patch context lines. Merge `main` in before asking for review.

## 2026-12-12 · all repos · "review em all, fix all issues" sweep
- Request (the studio lead, via another session): review everything and fix every
  open issue across ROMA. The open items came from the review records in
  AgentEvals, the open issues and the red-team reports.
- Merged:
  - SourceControl #38: `cargo xtask` fails a test step that ran no tests,
    after a merge of mine made the red-team suite run 0 of 293 tests and
    print PASS.
  - SourceControl #39: #37's review notes, and four gaps its red team found
    in the counter-file path check. RN-8, a hard link the client makes
    itself, is refused at the next open; the window before that open is an
    accepted limit.
  - Dashboard #45: a team's history, 10 ms -> 0.12 ms.
  - Dashboard #46: a test reproducing issue #44, ignored until decided.
  - .github #8: light motes behind the org logo (the studio lead's request).
- Open PRs (merge when the independent pass and the gate allow):
  - SourceControl #40: issue #35, a protected branch made from unreviewed
    commits by two pushes, is now T127. The red team found RP-5 (medium),
    RP-7 and RP-10; all fixed.
  - SourceControl #43: RV-10 (names on the receiving side) and RV-3 (T124,
    a pull in the hub judged like a push).
    - The red team for names found two medium regressions in my first
      version; both fixed.
    - The red team for hub pull found three high issues; all fixed.
    - RH-10 and RH-16 are shared with push: issues #41 and #42.
  - SourceControl: issue #42 implemented (see the decision below), red
    team running.
- Decisions:
  - The studio lead, 2026-12-12: SourceControl #42, yes. A branch whose commit
    carries no rules file follows `main`'s rules.
  - Waiting:
    - Dashboard #39: may seat-only powers be handed on?
    - Dashboard #44: does reparenting a voting body need a motion?
    - Git imports: refuse Windows-invalid names (T116), or keep exact Git
      round-trips? Settled 2026-12-17: keep the refusal (SourceControl #58).
- Lessons:
  - Every red team found something real in my first version: 3 high, 3
    medium and several low, across four changes. The pattern: my fixes
    were right on the attack I tested and wrong on the cases next to it
    (legacy data, a remote setting, second parents, a missing journal).
    Ask the red team about those cases before writing the fix.
  - Measure regressions on the paths people use every day. My own runs
    caught three: a person's repository with no remote treated as the
    hub; a clone of a legacy hub; take-remote losing the lock check.
  - When a red-team test's expectation no longer fits the fixed design,
    change it openly in the report (`rh_13`). When the fix belongs
    elsewhere, ignore the test with the issue number (`rh_10`, `rh_16`).
    Never quietly weaken it.

## 2026-12-12 · SourceControl · cycle 7: vault rollback (T5); review lessons
- Merged: SourceControl #37 (squash 2ba3473). Passed the independent
  review at its head.
- Before: a server could hand back an older copy of the vault (index and
  objects), silently undoing private files. T5 was Accepted.
- Change: each client keeps the highest index counter it has seen per
  vault in `<key file>.seen` (`SC_VAULT_SEEN`), and refuses a vault whose
  counter goes back. A write that cannot be remembered is refused. T5 is
  Mitigated for any client that used the vault before.
- Speed (release, 300 entries): put 0.45 -> 0.78 ms, get 0.080 -> 0.082 ms.
- Red team (fresh session): no critical or high findings. Fixed RB-3, 4,
  9, 10, 21 and 23. RB-5 (a crash between a write and the counter update)
  and RB-6 (eviction past 4,096 vaults) are accepted. RB-1, 20, 22 and 24
  are open (see Next up).
- Lessons:
  - Under concurrency, the retry after a "went back" read must compare
    against the highest counter seen *before* it. Comparing against a
    fresh value raised a false alarm on about 1 run in 2.
  - My first fix for RB-9 refused a valid path. An existing test caught
    it; a sabotage run also showed that one check had no test.
  - When merging `main` into a branch, I dropped a `--test` from the
    red-team list. `cargo xtask redteam` then ran 0 tests and printed
    PASS. I caught it because the step took 0 s. `xtask` should fail a
    step that runs no tests (Open problems).
- Review process (applies to every repo):
  - A "changes requested" review does not change `review-gate`, and
    `merge_pr.py` only reports the gate's status. Read the PR's comments
    when waiting; polling the gate alone missed a review on #36 for about
    1.5 h.
  - The gate's 15-minute sweep, which should pick up reviews recorded in
    AgentEvals, has never run in SourceControl or Dashboard (no
    `schedule` runs in their Actions history). #37 passed at 14:44 UTC
    and stayed pending until I triggered the gate by hand. Until that is
    fixed, after a review lands, run the gate with
    `gh api -X POST repos/<r>/actions/workflows/review-gate.yml/dispatches -f ref=main`.

## 2026-12-12 · rule: merge only with a green `review-gate` status
- SourceControl #32 (399 lines) and #33 (888 lines) were merged by this
  log's SourceControl lane while their `review-gate` status was pending
  ("waiting for independent review"). The merge loop read check runs, saw
  the gate's job green, and never read commit statuses. The rule was
  already in standards/review-before-merge.md; the lane had not read it.
- From now on: merge every PR with `python3 tools/merge_pr.py`, which
  refuses unless every check and every commit status (review-gate
  included) is green and the branch contains `main`. A PR of 300+ lines
  waits for the independent reviewer's pass; start other work meanwhile.
- #32 and #33 still need the independent pass they skipped.

## 2026-12-12 · SourceControl · cycle 5: landing vs branch count; review of #28
- Merged: SourceControl #33 (fixes issue #30), #32 (review of #28);
  AgentEvals #41 (ledger: 1 finding).
- #30: landing slowed as branches piled up: 2.2 / 6.6 / 26 ms at 10 /
  300 / 1,200 branches (release, median of 9). Now 2.1-2.7 / 2.8 / 5-6
  ms. Cause: every new-branch push read every branch's rules and walked
  every branch's history (the walk was mine, from #11).
- Failed first attempt: skipping the walk alone reached 21 ms; timing each
  stage showed the per-branch rules read was the cost. The fix keeps a
  per-commit rules index at the remote; the red team then showed the first
  version grew without bound (RR-9 to RR-12, fixed). RR-8 (a hand-written
  lie in the remote's .sc/local) not fixed: named reason, like T55.
- Review of #28 (asked for by the studio lead): 1 low defect, an import
  into an empty repository exempted every branch from the rules. My first
  fix was worse than the bug (RI-1, high: one import could create a
  protected branch from unreviewed commits); the red team caught it
  before merge. Lesson: never judge incoming data against other incoming
  data; judge against what was here.
- Next: the commit-graph index (history-length scaling, RA-8, T92).

## 2026-12-12 · AgentEvals + Driftlight · research v2/v3, review fixes, baselines
- Merged: AgentEvals #31, #33, #35 (harder research evals), #34 and #38
  (answer-key leak check, fetch hardening, a false-positive fix), #37
  (ledger), #39 (record the start commit), #24/#40 (results); Driftlight #16.
- Review (a fresh agent run from the authoring session, so `author-later`,
  not independent): 11 defects in AgentEvals #18 and Driftlight #13, all
  fixed with tests. Worst: the public repo's answer keys could be copied by
  agents given the web; one bad page lost a whole run's results.
- Baselines, claude-opus-5-5, 5 trials each: every version scored 1.00
  (sd 0); quotes found on cited pages 0.98-1.00; about $0.6-1.0 per trial.
  The evals are at ceiling for this model: ready for other models, not for
  its regressions.
- Failed first: my copy check zeroed 4 of 5 honest trials (keys quote
  primary sources, so honest research matches them); fixed, re-run with
  `--supersedes`. A result file slipped into that fix PR, and a run recorded
  the wrong harness commit after I switched branches mid-run (fixed, #39).
  Lesson: run long jobs from their own worktree.
- Next: other models on the research evals; a private holdout set.

## 2026-12-12 · AgentEvals + Driftlight · research evals, frame check, UI
- Merged: AgentEvals #18 (research evals), #21 (frame check); Driftlight
  #13 (UI redesign).
- Research: `research/platform-terms` (10) and `research/market-sizing`
  (5). Answers must cite a URL and a verbatim quote or score 0; questions
  defeat recall (Epic's June 2025 split, Newzoo 2024 revised four times,
  a 2026 figure, Valve's undisclosed revenue). The harness fetches cited
  pages and checks quotes: 15/15 on the reference reports.
- Frame check (`harness frame`): seams, WCAG contrast on the status bar.
  Old Driftlight frames fail (seam at row 126); the redesign passes.
- Driftlight UI: big danger-coloured damage, life pips, tile shading,
  off-screen arrows, dimmed centred result. 5 new render rules; 3 fail on
  the old renderer.
- Blocked: no real agent runs (the CLI here reports a dollar cost; billing
  mode unknown). Driftlight still private: making it public is a settings
  change the session can't make.
- Next: research baselines per model; grade a written market brief.

## 2026-12-12 · all repos · independent review, batch 1
- Reviewed 28 code PRs merged in the last day (AgentEvals, this
  handbook's tools, SourceControl, Dashboard, Driftlight) by reading and
  running them. Docs-only PRs not reviewed.
- 22 confirmed defects in 15 of 28 PRs (2 high, 12 medium, 8 low), each
  with a test that fails before the fix: 6 security, 9 logic, 3 test
  gaps, 2 weakened checks, 2 CI. 17 fix PRs open, 5 issues (fix touches an open
  branch or needs a policy decision). Ledger: AgentEvals `reviews/`
  (#8 mechanism, #17 data); `harness defects` gives the rate per agent.
- Every defect was missed by self-review and green CI. Patterns now in
  [defect-patterns.md](../standards/defect-patterns.md): a rule enforced
  on one path but not its siblings; policy read from incoming data;
  checks that read one syntax; tests that pass with the code broken.
- Did not improve: fixes are not merged (independent fixes wait for a
  merge decision). Many squash commits name only "Claude", so the
  scoreboard can't tell the model.
- Next: review the PRs merged since, re-check fixed PRs.

## 2026-12-12 · SourceControl + Dashboard · second lane: file locks and governance
- Merged: SourceControl #18 (file locks, BUILD.md section 8); About #15
  (org-model: Position, Body, Motion, Regulation); Dashboard #30
  (positions), #33 (bodies, motions, votes), #35 (CSS fix), #36
  (regulations).
- Locks: `sc lock`/`unlock`/`locks` for public binary files, a
  hash-chained lock log at the shared repository, checked on push, land
  and Git import. Red team (fresh session) found 20; 18 fixed with tests
  (threats T117-T122), RL-17 and RL-19 open. 16 lock and 21 red-team
  tests; `cargo xtask check` passes.
- Governance: positions add permissions while held; bodies vote on
  motions that fill or empty their own seats and adopt, amend or repeal
  numbered regulations (two thirds). The studio lead's choice: "Build on
  the defaults" in the design. Three API tests cover every rule; each PR
  was browser-checked on desktop and phone, light and dark.
- Failed on the way: merging main into #33 dropped one CSS brace, so the
  Agents page lost its styles on main for one merge. Fixed in #35 with a
  test that fails unbalanced style sheets. Two threads both took migration
  0004; the one that merged second renumbered, as agreed.
- Did not do: `Agent-Time:` lines on these PRs (the rule landed mid-run).
  No speed claim for locks (RL-19 is unmeasured).
- Next: governance is done until the studio lead changes a default.

## 2026-12-12 · Driftlight + AgentEvals · headless playtest harness
- Merged: Driftlight #3 (`playtest/` crate, CI job `playtest`, interface
  `roma.playtest/1`); AgentEvals #16 (scoreboard reads it per PR).
- Before: one in-process replay test and one bot smoke match; nothing
  checked physics, and `World::fingerprint` missed action, facing,
  cooldowns, held buttons and the result, so some desyncs were invisible.
- Now every Driftlight PR replays 3 recordings and plays 800 bot matches
  with physics, desync and crash checks: 16 s release (CI job 32 s warm),
  0 failures. 23 tests plant a bug for each check; disabling a check fails
  its test.
- Found: a light-attack-only bot beats the full bot in 78% of decided
  matches (95% interval 71-83%), heavy-only 19%; a third of bot matches
  stall; bots never place blocks. Warnings, not failures: balance is the
  designer's call.
- Blocked: Driftlight is private and the scoreboard skips private repos,
  so its playtests won't show there until it is public. Linux only.
- Next: a bot policy that places blocks, so physics checks cover placing
  (a review branch, `review-spawn-block`, points at a bug there); fail a PR
  only on warnings it introduces.

## 2026-12-12 · AgentEvals + Dashboard · agent scoreboard and auditor
- Merged: AgentEvals #6 (scoreboard), #7 (auditor); Dashboard #32 (Agents
  page); CI fixes About #17, Website #4, Dashboard #34, SourceControl #22,
  this handbook #18 (also `Agent-Time:`/`Agent-Tokens:` PR lines).
- Baseline (72 PRs, 6 repos): Opus 5.5 65/66 held up, 91% green first
  try, median PR open 3 min, ~1.1 CI min per merge. None settled yet.
- Auditor: every repo 91-94 before, 100 after. No PR workflow had a
  concurrency group; 4 of 6 had untimed jobs; About had a `TODO | TODO` row.
- Did not improve: task time. PRs and CI are fast, so slow tasks happen
  inside sessions; nothing measured that until the new PR lines.
- Next: Dashboard shows reported agent time once PRs carry it; go live
  needs a Dashboard host (open decision).

## 2026-12-12 · Driftlight (new) · first game repo
- Created ROMAGroup/Driftlight from `templates/game/`: a practice 2D
  dig-and-build fighter with its own small engine, built so the tools
  and agents learn from real game work (About decisions.md).
- First CI run found Dashboard's `report-action` had never worked: a
  `${{ }}` in an input description broke loading, and an empty optional
  input made the send step exit 1 silently. Both fixed in Dashboard PR
  #31, which now runs the action as a dry run in CI. New rule in
  [ci.md](../standards/ci.md): publish an action, run it in your own CI.
- SourceControl bridge on a Git repo with no `.sc-visibility` in its
  first commit: import marks every file private unless the new
  SourceControl repository has the policy in its working tree first;
  commit ids change on export because signatures are not kept. Steps in
  Driftlight's `AGENTS.md`.
- Did not work: the agent can only create private repos; the studio lead
  makes it public. Review requests to the PR author fail (422).
- Next: Driftlight's own engine (window, drawing, input), then a
  playtest of the slice.

## Next up
- SourceControl #36 (generation numbers): changes were requested (a wrong
  "no" from one bad number in the middle of a line). The fix is pushed
  and waits for another pass. Then BUILD.md section 9 (fork detection,
  T19), which builds on #37's counter.
- SourceControl vault follow-ups from #37:
  - from the review, minor: rotation's `copy_into` still raises the
    counter with a plain `+ 1`, and `refuse_inside` checks a symlink's
    parent, not its target;
  - from the red team: RB-1 (a wiped remote vault is re-created on push),
    RB-22 (no home directory and no key file), RB-20 (Windows), RB-24
    (network shares).
- Dashboard #45 (team history 10 ms -> 0.12 ms) waits for review.
- Another agent works in SourceControl too (Git bridge, #13): check open
  PRs before each cycle and keep to different files.
- Second lane: Dashboard People table on a phone and the open lock
  findings below.
- AgentEvals after that, per About's priorities.

## Open problems
- SourceControl: lock waiters poll with no queue (threat T82, Partly).
- SourceControl: landing time grows with history under the remote's lock
  (T92, RA-8): a fast-forward landing takes 2.7 ms at 5 commits and 31 ms
  at 1,500. The fix is #36, in review.
- SourceControl: `cargo xtask` reports PASS for a test step that ran no
  tests (a name passed without `--test` becomes a filter).
- review-gate: the scheduled sweep does not run in SourceControl or
  Dashboard, so reviews recorded in AgentEvals reach a PR only on its
  next push or a manual run. `merge_pr.py` does not show "changes
  requested".
- SourceControl: anyone who can open the remote's `.sc/lock` can stall
  every writer (T94); waits for the server.
- SourceControl: a lock file deleted while held gives two holders (T101,
  RV-9); waiters are protected, holders cannot notice on every OS.
- SourceControl: threat ids are picked by hand and two agents collided
  (T100-T103); check `awk -F'|' '/^\| T[0-9]+ \|/{print $2}'
  docs/security/threat-model.md | sort | uniq -d` before every PR.
- SourceControl Git bridge: untested on Windows (CI is Linux only); Git
  LFS, symlinks and submodules are listed, not imported.
- SourceControl locks: the shared repository compares public files only,
  so a locked file made private is checked only on clients (RL-17); the
  cost of the lock check on large pushes is unmeasured (RL-19).
- Dashboard: migration numbers are picked by hand; check `main` before
  numbering one when another thread is adding tables.
- Dashboard: one database connection serves every request in turn, so any
  slow query delays all of them. A team's history scanned `activity`
  without an index (about 15 ms at 150,000 rows); the fix is #45. Lesson
  from it: the server never runs `ANALYZE`, so measure queries without
  planner statistics. An index alone looked best with them, and was
  300x slower for busy teams without them.
- Driftlight is private, but About says every repo is public; the
  scoreboard skips private repos, so its playtest results are unread.
- Cloud sessions so far could not reach a local machine for local testing;
  all work ran in the cloud ([where-work-runs.md](../standards/where-work-runs.md)).

## 2026-12-12 · SourceControl · cycle 4: Windows and macOS in CI
- Merged: SourceControl #15 (platforms.yml: every test on Windows and
  macOS after merge, nightly, by hand), #17, #19, #21.
- Baseline: CI was Linux only; the first Windows run failed.
- Found and fixed, in order:
  - names Windows cannot write (`" < > | ? *`) could enter history on
    Linux and break every Windows checkout: now refused for new data (T116);
  - every `sc` command, even `--help`, overflowed Windows' 1 MiB main
    stack in a debug build: the CLI runs on a 16 MiB thread, and
    `tests/cli_stack.rs` checks it under `ulimit -s 1024` on Linux;
  - tests that could not build their case on case-insensitive file
    systems now run on Linux only; Git test harness fixes.
- Result: main green on Linux, Windows and macOS. The vault rotation fix
  (RV-17) and every lock test pass on Windows.
- Lesson: dispatch `platforms.yml` on the branch before merging anything
  OS-specific (`gh api -X POST .../workflows/platforms.yml/dispatches -f
  ref=<branch>`); waiting for main cost two red runs.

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

## 2026-12-12 · Dashboard · second lane: overview speed on old data
- Merged: Dashboard PR #29. Found by measuring, not guessing: three years
  of made-up studio data (10,000 entries, 175,000 monitor readings,
  150,000 history rows), release build, every page timed in a browser.
- Baseline: monitor readings came from a window over every reading ever
  logged: 107 ms per request, growing with age. Because one connection
  serves requests in turn, the overview's other calls waited behind it:
  124 to 132 ms each.
- Change: one indexed lookup per monitor. Result: 0.9 ms for the query,
  13 to 28 ms for the overview's calls. Same rows, same order.
- Tests: new API test for limits, order and tie-breaks; 77 server tests
  pass. A crawl of every page (desktop and phone, light and dark) found no
  console, CSP or HTTP errors.
- Did not improve: the People table on a phone needs a sideways scroll to
  reach its buttons (left for a UI cycle).

## 2026-12-12 · SourceControl · second lane: Git bridge
- Merged: SourceControl PR #13. BUILD.md section 11.
- Change: `sc git import` (whole history, every branch, again for new
  commits) and `sc git export`. Uses Git's own plumbing; no new crate.
- Result: a Git -> SourceControl -> Git round trip gives the same Git
  commit ids for every all-public commit: 126 of 126 in the benchmark.
  2,000 files and 126 commits: export 297 ms, import 913 ms, import again
  145 ms.
- Security: red team by a fresh session found 9 (2 critical: a hostile
  partial-clone repository could run its own `core.sshCommand` or
  `uploadpack` through a lazy fetch during import). All 9 fixed in the
  same PR with tests; threats T100 to T105.
- Tests: 11 bridge tests, 16 red-team tests; `cargo xtask check` passes.
- Did not improve: re-import with nothing new went from 14 ms to 145 ms,
  the price of checking the commits it builds on against Git.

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
