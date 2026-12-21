# Other languages

Rust is the default. Another language is allowed only where this page
says so (studio lead, 2026-12-18): TypeScript for web UIs, Dart with
Flutter for desktop UIs, and a short script where no build step fits.
JunkMaxxer is in Go: it joined ROMA that way (2026-12-21).

## Rules
- The repo's `AGENTS.md` names each language used and why.
- Use the language's standard formatter and linter, run in CI, with zero
  warnings in changed code.
- Pin the language version in the repo (for example `rust-toolchain.toml`,
  `engines` in `package.json`, or the Flutter version in `pubspec.yaml`).
- Prefer the standard library. Add dependencies under the same rules as
  [rust.md](rust.md#dependencies), and commit the lock file.
- Tests follow [testing.md](testing.md). Screens follow
  [agent-operable-ui.md](agent-operable-ui.md).
- Scripts that people run by hand work on Windows, macOS and Linux, or say
  which they need. Prefer `cargo xtask` for anything longer than a few lines.

## No Python in SourceControl or Dashboard
- No `.py` files, Python shebangs, `pyproject.toml`, `requirements*.txt` or
  other Python tooling in either repo. Dashboard's CI fails on them (the
  `no-python` job); SourceControl's will
  ([stack-plan.md](../improvement/stack-plan.md)).
- The handbook's shared CI jobs still run Python from this repo until they
  are ported ([stack-plan.md](../improvement/stack-plan.md)).

## Known uses
| Repo | Language | Why |
|------|----------|-----|
| AgentEvals | Rust; the Python 3.11+ harness until the port is done | Starts in about 1 ms against 81 ms. |
| Dashboard | TypeScript + React for the UI (Node 20+); Rust server | The browser is the platform. No Python. |
| SourceControl | Rust; Dart (AOT) + Flutter for the UI | Flutter replaces scui (About's decisions.md, 2026-12-18). No Python. |
| JunkMaxxer | Go, standard library only; Lean for proofs | One dependency-free binary; cross-compiles from any machine to Windows, macOS, Linux and most other Go targets. |
| DevelopmentHandbook | Python 3.11+, standard library only | Small checks every repo's CI runs; port planned. |

## Open decisions
- Stack for the Website. No default: ask before starting it.
- Default formatter and linter per language. Default: each repo picks the
  standard one and names it in its `AGENTS.md`.
