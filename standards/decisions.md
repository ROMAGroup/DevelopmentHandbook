# Decisions and open questions

Who decides what at ROMA, how an undecided question is marked, and how a
rule in this handbook changes.

## Who decides
- **The studio lead** is whoever About's
  [team.md](https://github.com/ROMAGroup/About/blob/main/team.md) names as
  having the final say. Today one person decides everything; the handbook
  says "the studio lead" so the rules hold as the team grows.
- When team.md names an owner for an area or repo (About's
  [repos.md](https://github.com/ROMAGroup/About/blob/main/repos.md)), that
  owner decides inside it. Otherwise the studio lead does.
- About wins on what and why; this handbook wins on how; a repo's own
  `AGENTS.md` wins for that repo only and says why it differs.

## What needs a decision
Ask the studio lead before you:
- add a repo, a shared library or anything used by more than one repo,
- change scope beyond About's listed priorities,
- deploy by hand, add a service or deploy pipeline, publish, spend money
  or contact anyone outside the studio (updating and deploying Rivet needs
  no asking: [deploys.md](deploys.md)),
- make a breaking change to an interface another repo reads,
- change a rule in this handbook or raise a budget in [speed.md](speed.md),
- choose anything listed under "Open decisions" on any page.

Everything else (how to write the code, which test to add, how to split a
PR) is the author's call, inside the rules.

## Marking an open question
- `TODO(<owner>)` marks a decision only that owner can make, for example
  `TODO(lead)` or `TODO(<github-login>)`. Older markers that name a person
  mean the same thing.
- Never fill a TODO with a guess. Follow its stated default if it has one,
  otherwise ask and carry on with work that does not depend on it.
- Each handbook page ends with an "Open decisions" list: the question, then
  the default that applies until it is decided.
- When a question is decided, replace the item with the rule on the page it
  belongs to, delete the item, and record big decisions in About's
  [decisions.md](https://github.com/ROMAGroup/About/blob/main/decisions.md)
  with the date and reason.

## Changing this handbook
- A rule changes only when the studio lead asks for it. The PR gives the
  reason and the date, then the author agent self-merges it like any PR.
- Update every page that mentions the rule in the same PR.
- Rules name roles ("the studio lead", "the author", "the owner"), never a
  person, a person's machine or a folder on it.

## Open decisions
- Owners per area and repo. Default: the studio lead owns all of them.
