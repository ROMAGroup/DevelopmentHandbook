# Decisions

The list of what needs asking is in [AGENTS.md](../AGENTS.md#how-to-work).
This page: who decides, and how a decision is marked, recorded and changed.

- **The studio lead** is whoever About's
  [team.md](https://github.com/ROMAGroup/About/blob/main/team.md) says has the
  final say. An owner named for a repo or area in About decides inside it;
  none is named yet.
- About wins on what and why, this handbook on how, and a repo's `AGENTS.md`
  inside that repo, saying why it differs. When two disagree, say in the PR
  which you followed, and get the wrong one fixed.
- `TODO(<owner>)` marks a decision only that owner can make. Follow its stated
  default; without one, ask, and carry on with what doesn't depend on it.
- "Open decisions" at the end of a page lists such questions with the default
  that holds meanwhile. When one is decided, put the rule on the page and
  delete the question. Big decisions go in About's
  [decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md),
  dated, with the reason.

## Changing this handbook
- A rule changes when the studio lead asks, or in a
  [model tune-up](../improvement/model-upgrade.md), which they asked to have at
  every new model. Even then the limits in this [AGENTS.md](../AGENTS.md)
  and each repo's, everything in [security.md](security.md),
  [secure-code.md](secure-code.md) and [deploys.md](deploys.md), what
  AgentEvals' `keep.toml` marks as theirs, and anything marked "(studio lead,
  date)" are only shortened. Propose dropping one, with the evidence.
- A rule for one repo goes in that repo's `AGENTS.md`; a fact about the studio
  goes in About.
- State a rule once and link to it. Change every page that mentions it, and
  `humans/`, in the same PR. When you add one, look for one to cut.
- Name roles, never a person or a person's machine: `tools/check.py` fails a
  page that names somebody.
