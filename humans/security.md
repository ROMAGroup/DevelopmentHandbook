# Security, for people

What to protect, what agents may touch, and how to read a security review.
You don't need to know how to code. **Something leaked, or you think so? Go
to [when-something-leaks.md](when-something-leaks.md) first.**

## What we protect
- **Keys:** anything that lets someone in or act as us. Passwords, sign-in
  codes, API keys, tokens, recovery codes, private key files.
- **People:** names with contact details, addresses, health, money.
- **The studio's plans:** unannounced games, story, art, deals.
- **The work itself:** nobody should be able to change it unseen.

Every ROMA repo is public. Anything put in one, or in an issue or pull
request, can be copied within minutes. Deleting it later doesn't undo that.

## Keys and accounts
- Use a password manager, a different password everywhere, and two-factor
  sign-in on GitHub, email and Claude. Email matters most: it resets the
  rest.
- Never paste a key into a chat, an agent session, a repo or a screenshot.
  If a key has to go somewhere, type it into that service's own page.
- Give each key the least it needs, for one app, with an end date.
- Share access by inviting a person, never by sharing a login. When someone
  leaves, remove them the same day.
- Nobody at ROMA, and no agent, will ask you for a password or a code. A
  message that does is an attack, even in a familiar name.

## What agents may and may not touch
- **Agents do, without asking:** change code, settings and environment
  variables in their own workspace and run anything there; review and merge
  their own changes once every check passes; update and deploy Rivet
  through its pipeline; do steps on a web page in the studio lead's Chrome.
- **Only with the studio lead's yes:** change who has access or how a repo
  is protected, set up a service, spend money, publish, delete data
  or a repo.
- **Only a person, always:** create, replace or cancel a key, and type a
  password or a sign-in code.

An agent can be talked into things by text it reads: a web page, an issue,
an email. So an agent that works freely should have nothing worth stealing
within reach: a container or throwaway account, no real keys. That works
better than asking it to be careful.

Today agents act through the studio lead's own GitHub account, so some of
these limits rest on agents following the rules.

## Our servers
What we host should have limits, so one visitor can't crowd out the rest, and
backups that were restored to see that they work. So far only test copies
were: no backup of Rivet on Fly has been. Yours to decide: which machine,
where backups go, who may reach it, how long things are kept.

## Reading a security review
Every change has a review, saved in AgentEvals under `reviews/approvals`.
You can judge one without reading code:
- **What did they try?** A good one lists attacks and what happened to each.
  "Looks safe" with no attempts is not a review.
- **Did they break it on purpose?** Look for "sabotage": the reviewer
  switches off a protection and shows that a test notices.
- **What wasn't tested?** An honest review says. If it matters, ask.
- **Who reviewed?** "Same-session" means a helper of the agent that wrote
  the change: quicker, less independent. SourceControl's security work
  always gets a separate session too.
- **"Changes requested" is good news.** The problem was caught before it
  went in. Worry if a big security change passed the first time.

High means someone could really get in, see or lose something. Medium needs
special conditions. Low is worth fixing, not worth stopping for.

## For the studio lead
On in every code repo since December 22, 2026, and worth checking on a new one
(Settings > Advanced Security): private vulnerability reporting (how outsiders
tell us), secret scanning with push protection (stops a known key before it
lands), and Dependabot (warns about unsafe libraries and proposes the fix).
All are free for public repos. Findings show in each repo's Security tab.
