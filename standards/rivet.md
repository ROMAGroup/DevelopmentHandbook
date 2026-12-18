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
- "Unknowns" are what Rivet could not see. Check them by hand.
- The passport adds to the repo's own check command; it never replaces
  it. Run that command as the repo's `AGENTS.md` says.

## When reviewing
- Fetch the PR head and run the passport against its base:
  `rivet passport --repo-dir . --base origin/main --head <head sha> --markdown`.
- Check the author ran the required tests, and read the consumers for
  breakage the diff doesn't show.

## Limits
- It reads code, it doesn't run it: calls made through traits, macros,
  reflection or strings can be missed. A build file change lists the full
  test suite.
- Rust, Python, JavaScript and TypeScript are understood. Dart, shell,
  YAML and docs are listed as changed with no consumers.
- Fast: 0.15 to 0.21 s on each ROMA repo's last merge (2026-12-18).
- Rivet looks wrong? Open an issue in ROMAGroup/Rivet with the passport
  and what it should have said.

## Where RivetGA is installed
The RivetGA App posts the same passport as the "Rivet: Change Passport"
check run on every PR in the repos it is installed on (Rivet and this
handbook since 2026-12-18). Read that instead of running it locally. It
informs; it is not a required check.

## Open decisions
- Make the passport a failing CI check? Default: no. A check that only
  prints can never fail ([speed.md](speed.md)); revisit when Rivet's
  validation module can flag a required test that wasn't run.
