# Reviewing a change

For whoever reviews: the author's fresh subagent, or another session. Your job
is to break the change, not to confirm it. You report; you don't edit, and you
never push to the branch under review, not even to merge `main` in: the gate
would count you as its author. The author does that.

## What to look for, most important first
1. **Is it true?** Find the line that does each thing the description claims,
   and does a priority or request need it?
2. **Is it right?** Edge cases, errors, every path to the guarded state. Run
   the tests. Read Rivet's passport on the head for what else it touches, and
   check that code by hand ([rivet.md](rivet.md)).
3. **Is it safe?** Secrets, permissions, new dependencies, any rule or check
   that got weaker, and [secure-code.md](secure-code.md).
4. **Does it repeat a known bug?** [defect-patterns.md](defect-patterns.md).
5. The repo's `AGENTS.md`, then speed ([speed.md](speed.md)). Style is the
   formatter's job.

**Sabotage it** in every review (studio lead, 2026-12-12): break each fix and
each key new line in turn, see a test fail, put it back. A break that no test
catches is a finding. Write them all down first, then let
`tools/review_record.py sabotage` try them in one go: it tells a caught break
from one that only stopped the build, and writes the result into the record.

A finding has a failing test or a concrete input that goes wrong, a place and a
quote from it; a suspicion is a question. **It blocks** when it is a
bug, lost data, a hole, a false claim in the PR, a check, rule or
limit that got weaker or disappeared, a missing test for the change itself, a
broken rule of the handbook or the repo, or a budget made worse. The rest,
like wording or tidiness, is listed and doesn't hold the merge (studio lead,
2026-12-25): no new round for it.

Put the test in your report as a fenced block with its path, so the author can
add it. A hole that people can reach on `main` today stays out of public
records until its fix is live ([security.md](security.md#a-hole-in-our-code)).
Run commands through `tools/review_record.py run`, so that the record holds
what really happened, and say what you didn't check. In a later round read only
what `tools/review_record.py delta` shows.

On a PR that removes instructions or rules, account for each removed line:
still said elsewhere, enforced by a tool, or no longer needed. A limit that
just disappeared is a finding.

## Reviews of merged changes
A separate session that checks merged PRs records what it confirms in
AgentEvals, for the scoreboard: a file per defect in `reviews/findings/`, and
one in `reviews/batches/` that lists every PR it read, clean ones too. Fields:
AgentEvals' [reviews.md](https://github.com/ROMAGroup/AgentEvals/blob/main/docs/reviews.md).
The fix's PR has the line `Review-Finding: <id>`.
