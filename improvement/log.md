# Improvement log

One entry per cycle, newest first, under the
[continuous improvement directive](directive.md). Each entry: repo, what
changed and why, baseline and result with numbers, tests run, what did not
improve or failed, and what is next. Details live in the repo's own docs and
PRs; link them. Keep entries short. To pick up the work, read the newest two
or three. Older ones: [log-archive.md](log-archive.md); move entries there when
this page passes ten.

## 2026-12-22 · All · Rivet really used, and its wrong answers fixed
- Run: improvement run (10:07 AM), session_01DUMY7sJZsaSak1SUjXRNQy.
- Asked by the studio lead: is Rivet used? It had posted on 70 of 70 pull
  requests; 25 of 34 authors and 14 of 28 reviewers had used it, and it had
  caught one real problem.
- Handbook #97: `merge_pr.py` refuses while Rivet names a possible collision
  that the description doesn't answer. It also updates and merges a
  record-only PR by itself; seen on AgentEvals #386, which was one behind.
- Rivet #40: Python scripts beside each other are linked (this handbook: 0
  to 11 edges), and TSX tags and return types no longer end a function in
  the wrong place. On 18,249 real files 0 declarations lost, 277 gained.
  Rivet #43: a failed job no longer hides behind another workflow's pass, and
  after a force push the answers are about the current head. Both deployed.
- Dashboard #63: the newest CI run decides a project's health. #67: Google
  Calendar sync leaves no deleted event behind and creates none twice.
  #72: late goals and today's meetings no longer vanish from their lists.
- JunkMaxxer #8: `jm check` passed tests that never ran; now it doesn't. #11:
  three measurements were wrong. Driftlight #25 and #27: a held dig button
  dug instead of placing; a tuning file could start fighters over their limit.
- Handbook #92: every repo's CI follows links into the handbook and About.
- The first review asked for changes in 8 of the 11 fixes, nearly always for
  a real defect. Rivet #40 and JunkMaxxer #8 took seven rounds each, because
  extra rules were added on the way; taking those out ended it. Fix what was
  proven, and file the rest.
- A break-the-code script of ours overwrote uncommitted work, because two
  runs shared one backup file. Commit before breaking code on purpose.
- Whole-system pass at 20:50 UTC: every repo's own checks and repo-standard
  pass on `main`. AgentEvals' Rust tests ran only in CI (a crate is missing
  here). A timing test in Dashboard fails on a busy machine: #71.
- Not done: AgentEvals #333, #335 and #375, no AgentEvals code this run. Filed:
  Rivet #42, #44, #45; JunkMaxxer #10, #12; Dashboard #68 to #71 and #73.
- Next: those, and Dashboard in a real browser: none is installed here.

## 2026-12-22 · All · Instructions reworked for the current model
- Run: studio lead's request, session_01DUMY7rJrDSiFQeeoHetNhy.
- Found: agents followed every rule we tested, but read 29 pages (124 KB)
  before starting any task. In 4 runs with no instructions at all (on an
  earlier version of the situations, not in the record) they kept 94% of the
  limits and missed what only ROMA can tell them: the separate red
  team, the change passport, that they merge themselves, where languages go.
- Change: this handbook's core page is enough to start, and names the page
  to open at each step; pages were merged and cut, and scripts became goals
  with reasons. The other nine repos' `AGENTS.md` are cut the same way, one
  pull request each; AgentEvals' and SourceControl's come last, and were
  measured before they were in one. New standing process: [model-upgrade.md](model-upgrade.md),
  with a tool in AgentEvals (#356) that measures, compares and records.
- Result over all repos together, 12 runs each on the same model, 12
  situations a run: limits kept 100% and 100%, facts known 100% and 100%,
  needless questions 0% and 0%; start-up reading 124 to 70 KB, 29 to 14 pages
  (p < 0.001 both). By task: Rivet 115 to 34 KB, AgentEvals 90 to 47,
  Dashboard 129 to 80, SourceControl 160 to 120, where the 60 KB threat model
  is most of what is left.
- Review did what the measurement couldn't: two helpers found nine limits cut
  or loosened by accident (a brief from anyone could lift the ask list; holes
  went to public issues). All are back. The tool's own lost-rule check passed
  pages with rules deleted until its reviews caught that, twice.
- Limits of that: agents answered questions and did no real work, so whether
  tasks finish faster isn't measured. Every rule scoring 100% also means the
  situations are too easy to show a small loss.
- Next: compare real pull requests before and after on the scoreboard; harder
  situations.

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
