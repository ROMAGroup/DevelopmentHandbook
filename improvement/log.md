# Improvement log

One entry per cycle, newest first, under the
[continuous improvement directive](directive.md). Each entry: repo, what
changed and why, baseline and result with numbers, tests run, what did not
improve or failed, and what is next. Details live in the repo's own docs and
PRs; link them. Keep entries short. To pick up the work, read the newest two
or three. Older ones: [log-archive.md](log-archive.md); move entries there when
this page passes ten.

## 2026-12-23 · All · Leftovers finished before a pause
- Run: improvement run (10:07 AM), session_01DUMY7qFkPtZcXs8YspwbAf. Cut to a
  wrap-up minutes after it began: the studio lead asked to finish open work,
  fix the bugs found and stop until the usage reset of 2026-12-24.
- The seven repos with tests, run together on that morning's `main`s: all pass,
  and `repo_standard.py` passes on ten. No red check anywhere. SourceControl's
  take longest, 9.5 minutes. `.github` has no tests (#104).
- Dashboard #81: a test for a tie the picture comparison never met, and a
  timing test less likely to fail on a slow machine. Reviews of #53 and #81
  found that CI picks its jobs by file names and missed three cases: changed demo data that a
  web test reads, moved files, and names with accents. #81 and #83 fix them;
  the jobs' own shell on real commits shows each case caught.
- AgentEvals #445 takes out the scoreboard's unused reviewer-account mode
  (#399): the same board from 36 real pull requests with and without it.
  #450 (part of #375) guards 22 more limits, most of them JunkMaxxer's,
  Driftlight's and `secure-code.md`'s: with each taken out in turn,
  `tuneup keep` fails. It adds 22 situations; the current model gets all 70
  right, so a small loss still wouldn't show.
- Two items carried since 2026-12-18 were already done and are off the list:
  Firefox and Safari runs of the guide's pages, and names in demo ids.
- Lesson: a plain copy of a Git worktree shares the original's Git state. A
  reviewer's copy moved the author's branch pointer, and the next commit there
  undid someone else's merged work. It was seen in the diff against `main`
  before review and put back. Give a reviewer a clone, and read that diff after
  every merge of `main`.
- Not done: #104 needs a licence chosen for `.github`; #106 loosens the gate,
  so it is a security choice; JunkMaxxer #10. From #450's review, for #375:
  a few single rules, such as registry edits, can still vanish unnoticed; six
  new parts have no situation; one situation doesn't offer refusing a link,
  which is what SourceControl does; harder situations.
- Next: Driftlight's bots. In that day's playtest (`--matches 200`) light
  attacks alone beat the full bot in 169 of 196 decided matches, 28% of heavy
  attacks landed and no block was placed. A first draft that looks ahead before
  a heavy attack is in the run's notes, not measured.

## 2026-12-23 · All · Real work timed and graded, and a red main
- Run: improvement run (8:07 PM on the 22nd), session_01DUMY7rfDZ3T2nZayBqj7e6.
- Asked by the studio lead: does a new model make real work faster or better?
  AgentEvals #407 and #416: `harness work` times and grades real reviews and
  fixes at every model upgrade. First baseline (28 trials): 44 of 50 known
  defects found, 8 of 8 bugs fixed, 155 s a review, 215 s a fix (#425). It
  compares models, side by side in one session, and not yet reworked
  instructions: what that lacks is AgentEvals #428. A fifth faster would
  show, a tenth wouldn't; quality is near its ceiling.
- Dashboard's `main` went red at 02:48 UTC on a test that timed one call
  against another on a busy machine (#71). #76 takes the fastest of five, and
  takes the guide's pictures at a fixed date (#73): the bot no longer finds
  "new" pictures after each merge. Two runs of one commit still differed by 35
  and 25 pixels, so rounding that small is ignored.
- Handbook #105: tests for the review gate's untested breaks (#102).
- JunkMaxxer #14: work that finished in time failed its grade as "timed out"
  when a child it left behind outlived the deadline (#12).
- All repos' checks together: pass, but for Dashboard's test above and one in
  AgentEvals, open as #427. One SourceControl test runs as another user and
  failed in a folder only root can read; it passed in one that isn't.
- Reviews asked for changes on every one of the five changes: leaked answers
  in the trials' folders, an arm left out in silence, late work that could
  pass a grade. The first eight baseline trials were thrown away for the leak.
- Lessons: with several sessions in a repo, look at `main` again during a run,
  not only at its start; Dashboard's was red for an hour and a half before
  this one noticed. Review records go in a pull request of their own: two that
  rode along with code had to come out again.
- Not done: AgentEvals #333, #335, #375, #399; Dashboard #68 to #70;
  JunkMaxxer #10; Rivet #42, #44, #45, all left for later. Three leftover branches stay, because tags and deletions are refused
  from the cloud: Website `claude/project-thread-ezkg9z`, AgentEvals
  `claude/roma-reviewer`, Dashboard `bot/guide-screenshots`.
- Next: those, #106, AgentEvals #427 and #428, and harder reviews for the comparison.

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

## 2026-12-22 · SourceControl · An extra run on its core
- Run: studio lead's request, session_01DUMY7sen3gA8y6scbJba5R, with every
  decision left to it.
- Big files (#102): `sc` held every changed file in memory. Now a 1.5 GB file
  is committed in 67 MB instead of 1,440 and cloned in 11 instead of 1,438;
  20,000 files commit in 2.5 s instead of 4.7; files can be 512 GiB (was 2).
  Cost: a large file commits slower (2.6 to 3.7 s for 1.5 GB), because it is
  now scanned for secrets to its end; before, nothing over 8 MiB was.
- Branch rules (#97): a branch's own rules add to `main`'s and never replace
  them. Fixed in #95: timing tests that failed on slow machines, private
  rules for names that can never be stored (they protected nothing, now
  refused), a false tampering error after a key change.
- Secret scan (#110, first #107): code that only leads to a secret, such as
  `private_key = read_key(&path)`, is no longer refused. Files refused across
  ROMA's histories: 32 to 17; what is left is fake secrets in tests and URLs
  quoted in reviews.
- Check time (#108): `check` took 341 s of its 300 after #102, whose tests
  write gigabytes. Libraries are now optimised for tests and the longest test
  files start first: 206 to 252 s with CI's cache, with nothing run less.
  Without it 437 s: `main`'s first run after the merge broke the budget for
  that, and a second run, with the cache, passed (#109).
- Flutter app (#106), built as a desktop program on Linux for the first time
  since it reached `main`: 20,000 changed files took 2.1 GB and 14 s of
  processor time to show, now about 265 MB and 1.1 s.
- Dashboard #61, #62 and About #31: powers held through a seat can't be
  passed on, and a body that has voted moves only by a vote.
- Reviews found what the authors' tests didn't: two ways round the rules in
  #97, one of them made by the fix for another finding; a private file that
  could reach Git after a killed switch in #102; an invisible row that took
  the keyboard in #106. The secret scan took three rounds: twice a password
  in the lines below a call got through, because the fix listed ways a line
  can go on, and there is always one more. It passed once the rule was turned
  round: any secret in the next line counts, unless it is given to another
  name. Running 108 shapes of code through the old and the new version showed
  what each list missed.
- Mistakes. #97 was merged on a re-run: one test had failed on Windows on the
  same head, the cause was known (it needed a fast disk) and its fix was
  waiting in the next change. It failed again on `main`, red for an hour and
  a half and holding up two other changes, until #104 made it follow events,
  not a clock. The fix belonged in #97. #102 passed its time budget on a fast
  runner and broke it on `main`, red for nearly two hours. Also: closed #42
  saying a test ran that was still ignored (corrected there; it runs now).
- Not tested: macOS (paused), access lists that Windows inherits, the app as
  a Windows program.
- Next: what the last review of #110 left (four low findings), #109 (a CI run
  without its cache can still break the budget), #98 (accept a known fake
  secret; without it five of our repos can't be imported whole), #99
  (compress what is stored), #96 joined with #102 (#102's second review lists
  what each side must keep), and two nits from that review: an untested read
  error in `commit`, and a real file named like a leftover can't pass the Git
  hook.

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
