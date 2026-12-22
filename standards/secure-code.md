# Secure code

What ROMA's reviews keep finding in code that guards something, parses
outside input or reaches the network. Each rule: the goal, a case a review
caught (fixed), and the test that proves it. For the author and the
reviewer; guards in general are in [defect-patterns.md](defect-patterns.md).
Cryptography and sign-in always come from maintained libraries, never our
own. Anything not meant to be public needs a login, and access checks
permissions, not role names.

## Rules
1. **What a guard can't read, finish or find counts as a no.** Seen: an
   audit skipped `.mts` files and reported clean; a limits file behind a
   broken link counted as "no limits". *Test:* missing, unreadable, timed
   out and unknown each get the strict answer.
2. **A yes belongs to exactly what was judged:** this commit, this base,
   this person. Seen: an audit made against another base cleared lines it
   never saw; lines written while resolving a conflict landed unaudited.
   *Test:* move the base or head after the yes, and expect a refusal.
3. **Resolve first, then decide.** Links, `..` and absolute paths for a
   file; every redirect and the address really connected to for a URL.
   Seen: a private file read as Public when named by its absolute path, or
   through a link. *Test:* one case per way in.
4. **Bound the whole job, not each step.** Seen: a reply that unpacked to
   nothing held `sc` past every time limit; 1 MiB of unmatched brackets
   would have held Rivet for minutes. *Test:* double hostile input and
   expect about double the time (SourceControl's `tests/growth`).
5. **Errors, logs and public answers leak too.** Seen: a parse error
   quoted an address with its token; a public page's API showed who worked
   when. *Test:* send a fake secret down each failing path and search all
   output for it; read every public endpoint signed out.
6. **Write the record before the act, in our words.** Seen: a request
   killed halfway left no trace; a site could make its own line read
   `refused`. *Test:* kill it midway, and let the other side answer oddly.
7. **Passed-on power only shrinks, and ends when taken back.** Seen: limits
   "narrowed" for one run allowed more than the person's own; no test
   noticed the revoked-token check being removed. *Test:* narrow by every
   kind of rule; use a revoked token.
8. **Text from outside is marked as such before a model or person reads
   it.** Seen: a site's content type posed as an instruction to the agent.
   *Test:* outside text can't end its own border or appear beyond it.

## By stack
| Stack | Where ROMA's own risk is | Held by |
|-------|--------------------------|---------|
| Rust | Parsers of files, packets and Git data: sizes, nesting, arithmetic | `forbid(unsafe_code)` (not in Dashboard); SourceControl's `xtask redteam`, `audit` and `fuzz` (packets only); review for the rest |
| TypeScript | A screen hiding what the API still sends; links people type | Server access tests; strict CSP; `npm audit` in Dashboard's CI |
| Dart, Flutter | Text from repos and pages shown as ours; anything shipped in the app is public | Review: `sc` is called with an argument list and makes every decision |
| Go (JunkMaxxer) | It runs commands and changes machines | Standard library only; its confirm tokens and seal |
| GitHub Actions | Outside text in scripts, moved tags, `production` | repo-standard ([ci.md](ci.md)); the review reads the rest |
| Rivet | Every payload and repo is a stranger's | Signature checked before reading; never runs analysed code; a token per repo |

"Review" means nothing else catches it, so look there first.

## Reviewing
Name who could attack the change, what they control and what they would
gain, then try the rules above that apply. In the record, say which you
tried and what happened, and "not tried" for the rest.

## Open decisions
- Dependency advisories in every repo's CI. Today: SourceControl's crates
  and Dashboard's npm packages. Default elsewhere: Dependabot.
