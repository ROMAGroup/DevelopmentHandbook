# Other languages

Rust is the default. Another language is fine when it is clearly the better
tool: a web front end, a small script, or a harness such as AgentEvals
(Python).

- The repo's `AGENTS.md` names each language used and why.
- Use the language's standard formatter and linter, run in CI, with zero
  warnings in changed code.
- Pin the language version in the repo (for example `.python-version`,
  `engines` in `package.json`, or `rust-toolchain.toml`).
- Prefer the standard library. Add dependencies under the same rules as
  [rust.md](rust.md#dependencies).
- Tests follow [testing.md](testing.md).

## Known uses
| Repo | Language | Why |
|------|----------|-----|
| AgentEvals | Python 3.11+, standard library only | Harness around agent CLIs; evals are Rust first. |

## Decided by Pranav
- TODO(Pranav): default stack for web apps and sites (Dashboard, Website).
- TODO(Pranav): default formatter and linter per language, once a second
  language is in real use.
