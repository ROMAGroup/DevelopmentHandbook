# Other languages

Rust is the default. Beside it, only these (studio lead, 2026-12-18):
TypeScript for web UIs, Dart with Flutter for desktop UIs, and a short script
where no build step fits. JunkMaxxer joined with Go and keeps it.

| Repo | Language | Why |
|------|----------|-----|
| AgentEvals | Rust. The Python harness only until its port is done: new commands go in Rust | Starts in about 1 ms against 81 ms |
| Dashboard | Rust server, TypeScript and React UI. No Python | The browser is the platform |
| SourceControl | Rust, and Dart (AOT) with Flutter for the UI. No Python | Flutter replaces scui (About's decisions.md) |
| JunkMaxxer | Go, standard library only; Lean for proofs | One binary without dependencies |
| DevelopmentHandbook | Python 3.11+, standard library only | Small checks for every repo's CI; a Rust port is planned |

**No Python in SourceControl or Dashboard** means no `.py` files, shebangs,
packaging files or notebooks; their CI fails on them. The shared CI jobs still
run Python from here until the port ([stack-plan.md](../improvement/stack-plan.md)).

- The language's usual formatter and linter run in CI with no warnings. Pin the
  language version in the repo, and commit the lock file.
- Dependencies follow [rust.md](rust.md#dependencies).
- A script that people run by hand works on Windows, macOS and Linux, or says
  which it needs. Prefer `cargo xtask` for more than a few lines.

## Open decisions
- Stack for the Website. No default: ask before starting it.
