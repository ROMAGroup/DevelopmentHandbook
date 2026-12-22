# Stack migration plan

Order of work for the studio lead's 2026-12-18 stack decision (About's
decisions.md). Top priority for improvement runs until done. Tick a step
by editing this page in the PR that finishes it, or right after
that PR merges; never before.

## Where it started (2026-12-18)
- AgentEvals: the harness is Python (`harness/`, about 3,700 lines, 2,300
  of tests), plus `systems/*/probes.py` and two research graders
  (`tests/test_report.py`). Baseline on a 4-core cloud Xeon, median of 20:
  `python3 -m harness --help` and `list` 81 ms, `report` 90 ms; 190 unit
  tests in 11.7 s.
- SourceControl: one Python file, `ui/bench/measure.py`. Its UI work is
  scui in `ui/` (Rust engine, prototype). Flutter replaces it: no new work
  on scui; its code stays where it is for reference and benchmarks.
- Dashboard: no Python files.
- Shared CI: the handbook's `tools/*.py` run in every repo's CI.

## AgentEvals to Rust (`crates/harness/`)
1. [x] `list`, `report`, `report --regressions`, byte-identical
   (`parity.sh`): about 1 ms to start (AgentEvals #196, merged 2026-12-19).
2. [ ] `selftest` and `check`, then switch CI to the binary (`selftest`:
   AgentEvals #255, merged 2026-12-19; `check`:
   AgentEvals #321, merged 2026-12-22). Left: CI still runs the Python one.
3. [ ] `run` and the runners, then `prs`, `defects`, `sessions`, `audit`
   (`defects`: AgentEvals #289, merged 2026-12-21).
4. [ ] `system` with the probes, then `learn` and `frame`.
5. [ ] Research graders in Rust; bump each eval's version.
6. [ ] Delete the Python harness once every command passes parity; the
   docs then say `harness <cmd>`.
Each step: parity script green, startup measured, tests ported, not cut.

## No Python in SourceControl and Dashboard
1. [x] Dashboard: CI job fails on Python files (Dashboard #47, merged
   2026-12-18); it blocks merges since this handbook's #72. Dashboard #48
   widens what it catches.
2. [x] SourceControl: `measure.py` ported to Rust (`ui/bench`), and the
   same CI job (SourceControl #90, merged 2026-12-22).
3. [ ] Port the handbook's `tools/*.py` to Rust, so these repos' CI runs
   no Python at all.

## SourceControl UI in Dart (AOT) + Flutter
1. [x] Decision recorded in About's decisions.md; scui frozen
   (About #23, merged 2026-12-18).
2. [x] Get the Flutter SDK into the cloud workspace and CI
   (SourceControl #89, merged 2026-12-22).
3. [ ] Scaffold `app/` (Flutter desktop): one screen, the history list,
   fed by `sc` JSON, with every hook in
   [agent-operable-ui.md](../standards/agent-operable-ui.md). The Changes
   screen is in (SourceControl #89). Left: the platform folders that make
   it a desktop program, and rows built only when seen.
4. [x] Measure it against scui's budgets (docs/ui/engine.md); report any
   budget it misses to the studio lead. On the studio lead's PC
   (2026-12-18) it missed all four: 239 to 261 MB, 64 to 65 threads,
   first frame 438 to 681 ms and idle CPU 0.3 to 1.35%, with other apps
   busy. Separately, in a cloud Linux test an empty Flutter app idled at
   263 MB and 27 threads. The studio lead kept Flutter (2026-12-19) with
   about 280 MB idle memory; the agents raised the thread budget to 70.
   First frame and idle CPU keep scui's budgets and still need a run on a
   quiet PC. Budgets: engine.md via SourceControl #86; decision: About
   #24. Keep building in Flutter.
5. [ ] Then the screens BUILD.md section 5 asks for.

## Open decisions
- Whether `sc`'s tests that call `python3` to check other people's repos
  count as Python use. Default: they stay; they test input, not our code.
