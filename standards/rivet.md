# Rivet's change passport

Rivet tells you what a change touches and which tests prove it. Agents
run it before opening a PR and when reviewing one.

## Install, once per machine
```sh
cargo install --git https://github.com/ROMAGroup/Rivet --locked rivet-cli
```
About a minute; then `rivet --help`. Update by running it again.

## Before opening a PR
- From the repo root, on your branch:
  `git fetch origin main && rivet passport --repo-dir . --base origin/main --markdown`.
- Run every test it lists under "Required validation", or say in the PR
  why one doesn't apply. Paste the passport's first line (its counts) and
  the tests you ran under "How it was tested".
- Read "Downstream consumers": code that uses what you changed. A changed
  function with consumers needs a test through one of them, or a reason.
- "What Rivet could not determine": check each item by hand.
- On a RivetGA check run, also read "Why CI failed" (fix what this
  change likely broke; report flaky or base failures, don't retry them
  away), "CI checks at risk" (run those first) and "Possible collisions
  with open changes" (coordinate with that PR before merging).
- The passport adds to the repo's own check command; it never replaces
  it. Run that command as the repo's `AGENTS.md` says.

## When reviewing
- Fetch the PR head and run the passport against its base:
  `rivet passport --repo-dir . --base origin/main --head <head sha> --markdown`.
- Check the author ran the required tests, and read the consumers for
  breakage the diff doesn't show.

## Agents and flow, where the worker's database is reachable
- `rivet mcp --db FILE` serves `get_change_context`,
  `get_validation_plan`, `explain_finding` and `report_work_result` over
  MCP. Report what you did on a PR with `report_work_result`.
- `rivet flow --db FILE --repo github:OWNER/NAME --markdown` shows where
  merged PRs waited: review, CI or merging.
- Cloud sessions can't reach the hosted database yet; use the check run.

## Limits
- It reads code, it doesn't run it: calls made through traits, macros,
  reflection or strings can be missed. A build file change lists the full
  test suite.
- Rust, Python, JavaScript and TypeScript are understood. Dart, Go
  (JunkMaxxer), shell, YAML and docs are listed as changed with no
  consumers: find those by hand.
- Fast: 0.15 to 0.21 s on each ROMA repo's last merge (2026-12-18).
- Rivet looks wrong? Open an issue in ROMAGroup/Rivet with the passport
  and what it should have said.

## Where RivetGA is installed
The RivetGA App posts the same passport as the "Rivet: Change Passport"
check run on every PR in the repos it is installed on: every ROMA repo
with a PR since 2026-12-18. Read that instead of running it locally. It
informs; it is not a required check. If it has no CI sections (first bullet
list, "On a RivetGA check run"), the hosted copy is older than Rivet's
`main`: read the CI jobs yourself.

## Open decisions
- Make the passport a failing CI check? Default: no. A check that only
  prints can never fail ([speed.md](speed.md)); revisit when Rivet's
  validation module can flag a required test that wasn't run.
