# Other languages

Rust is the default. Another language is fine when it is clearly the better
tool: a web front end, a small script, or a harness such as AgentEvals
(Python).

## Rules
- The repo's `AGENTS.md` names each language used and why.
- Use the language's standard formatter and linter, run in CI, with zero
  warnings in changed code.
- Pin the language version in the repo (for example `.python-version`,
  `engines` in `package.json`, or `rust-toolchain.toml`).
- Prefer the standard library. Add dependencies under the same rules as
  [rust.md](rust.md#dependencies), and commit the lock file.
- Tests follow [testing.md](testing.md).
- Scripts that people run by hand work on Windows, macOS and Linux, or say
  which they need. Prefer Python or `cargo xtask` over shell for anything
  longer than a few lines.

## Known uses
| Repo | Language | Why |
|------|----------|-----|
| AgentEvals | Python 3.11+, standard library only | Harness around agent CLIs; evals are Rust first. |
| Dashboard | TypeScript + React (web, Node 20+) | The browser is the platform; its UI tooling is far ahead of Rust's. Server is Rust. |
| DevelopmentHandbook | Python 3.11+, standard library only | Small checks every repo's CI runs. |

## Open decisions
- Stack for the Website. No default: ask before starting it.
- Default formatter and linter per language. Default: each repo picks the
  standard one and names it in its `AGENTS.md`.
