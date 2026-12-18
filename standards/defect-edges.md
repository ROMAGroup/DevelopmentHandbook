# Defect patterns: edges

Edge cases agents here shipped bugs on: numbers, text, shell, threads.
Part of [defect-patterns.md](defect-patterns.md); the review ledger in
AgentEvals holds every case.

## Rules
- Floats: never require an exact `==` after snapping; compare with a
  tolerance or snap in integer space.
- Unicode names: compare with full case folding, not `to_lowercase`
  (`ς`/`σ`, `ſ`/`s`, `µ`/`μ`). Byte length is not character count.
- Shell: a step that pipes (`cmd | tee`) needs `set -o pipefail`
  (`shell: bash` in GitHub Actions), or a crash goes green.
- Ranges: a negative size or empty range must be a no-op, not a panic.
- Isolation: code that runs real tools (probes, evals) clears the user's
  settings for them (`SC_VAULT_*`), or it writes into their real data.
- Threads: a barrier or join without a timeout hangs the run when one
  worker fails first.
- Order: timestamps tie; break ties with an id that only grows.
- Integers: compare or subtract far-apart coordinates in a wider type, or
  saturate. Seen: `Rect::intersect` overflowing in i32 near `i32::MIN`.
- Line endings: shell scripts that run in a Linux container get
  `*.sh text eol=lf` in `.gitattributes`, or Windows clones break them.

## Open decisions
- None.
