# Rivet's change passport

Rivet says what a change touches and which tests prove it. Use it on every PR
and in every review: before opening one, when reviewing one, and when CI fails.

RivetGA posts it as the "Rivet: Change Passport" check run on every PR in every
ROMA repo; read that. Before a PR exists, run it yourself:
```sh
cargo install --git https://github.com/ROMAGroup/Rivet --locked rivet-cli   # once, about a minute; again to update
git fetch origin main && rivet passport --repo-dir . --base origin/main --markdown
```

## What to do with it
- **Required validation:** run each test, or say in the PR why one doesn't
  apply. Paste the passport's first line and what you ran under "How it was
  tested".
- **Downstream consumers:** code that uses what you changed. A changed function
  with consumers needs a test through one of them, or a reason.
- **What Rivet could not determine:** check it by hand.
- **On the check run:** "Why CI failed" separates what your change likely broke
  from flaky or older failures; "Possible collisions" names open PRs: settle
  with them who merges first, and write what you did in the description as
  `Rivet: #97: <what you did>`. `merge_pr.py` refuses while one is open and
  unanswered; a clean passport asks for nothing.
- **Reviewing:** a consumer no test covers is where to try to break the change.

## Limits
- It reads code and doesn't run it: calls through traits, macros, reflection or
  strings can be missed.
- It understands Rust, Python, JavaScript and TypeScript. Dart, Go, shell, YAML
  and docs are listed as changed, without consumers.
- Apart from an unanswered collision, it informs and doesn't block. If it
  looks wrong, open an issue in
  ROMAGroup/Rivet with the passport and what it should have said.

## Also there
`rivet mcp --db FILE` serves the same answers over MCP, and takes back what you
did with `report_work_result`. `rivet flow` shows where merged PRs waited. Cloud
sessions can't reach the hosted database: use the check run there.

## Open decisions
- Whether the passport becomes a required check. Default: no, until it can flag
  a required test that wasn't run.
