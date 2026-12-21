# <Repo name>

<One paragraph: what this repo does and who uses it.>

Org context: read https://github.com/ROMAGroup/About/blob/main/AGENTS.md first.
How to work: follow https://github.com/ROMAGroup/DevelopmentHandbook/blob/main/AGENTS.md
in this repo. Rules below only add to or override it.
Cross-repo rules: https://github.com/ROMAGroup/About/blob/main/working-across-repos.md
Every PR: run Rivet's change passport first ([rivet.md](https://github.com/ROMAGroup/DevelopmentHandbook/blob/main/standards/rivet.md)), then
review it with a fresh subagent, record the verdict and merge with the handbook's
`tools/merge_pr.py` ([review-before-merge.md](https://github.com/ROMAGroup/DevelopmentHandbook/blob/main/standards/review-before-merge.md)).

This file is the single source of truth for agent instructions in this repo.
`CLAUDE.md` and `GEMINI.md` only import it. Edit this file, never those two.

## Status
<What works today, what doesn't.>

## Build and test
```sh
<exact commands, e.g. cargo fmt --check && cargo clippy --all-targets -- -D warnings && cargo test>
```

Local or interaction testing, if this repo needs it:
```sh
<exact commands to run locally, and what to check by hand>
```

## Layout
| Path | What goes there |
|------|-----------------|
| `<path>` | <purpose> |

## Repo-specific rules
<Only rules that differ from or add to the handbook, each with the reason.
Delete this section if there are none.>
