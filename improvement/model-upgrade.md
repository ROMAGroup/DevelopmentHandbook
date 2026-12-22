# When the model changes

ROMA's instructions are written for the model that reads them. Rules that
helped an older one can slow a stronger one down, so every time the agents move
to another model, the instructions are measured and reworked for it. A standing
part of the system (studio lead, 2026-12-22).

**Is it due?** From an AgentEvals checkout, with the exact id your system
prompt names:
```sh
cargo run -q --release --manifest-path crates/harness/Cargo.toml -- tuneup due --model <id>
```
Improvement runs check this first. If it says due, the tune-up is that run's
task: follow AgentEvals'
[model-upgrade.md](https://github.com/ROMAGroup/AgentEvals/blob/main/docs/model-upgrade.md),
which has the steps and the tool that measures, compares and records.

In short:
1. Read the model maker's current prompting guidance.
2. Measure agents on today's instructions.
3. Judge each rule: what goes wrong without it, does this model still do that,
   does a tool already stop it? Cut, move to a page opened later, or keep.
4. Keep every decision in AgentEvals' `tuneup/keep.toml`, and the limits that
   [decisions.md](../standards/decisions.md#changing-this-handbook) says are
   only shortened. If one of the studio lead's holds agents back, propose the
   change; don't make it.
5. Measure again, record both, and log the cycle in [log.md](log.md).

Pages say "the current model" and never name one, so that an upgrade doesn't
make them stale.
