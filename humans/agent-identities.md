# Agent identities: setup for the studio lead

**On hold: create no App or key, and switch no repo's gate.** The new gate
makes every change wait for a separate reviewer App. Since 2026-12-21 the
agent that wrote a change runs its own review, so it would block
everything. Step 3's branch rule and merge settings are still worth having,
with GitHub Actions as the source of `review-gate`. Step 1 has a cost: as
far as we know, claude.ai connects one GitHub account at a time, so Claude
could no longer push to repos that `roma-agent` isn't invited to, or read
private ones, your personal repos included.

Today every agent works through the studio lead's own GitHub admin
account. That lets an agent change the rules that protect `main`, and
nothing can prove the AI reviewer isn't the agent that wrote the PR. The
plan gives agents their own limited accounts. Agents can't do this setup:
it needs an owner, and it creates keys agents must never see. Do it in a
browser; never paste a key into a chat, a repo or a session.

## 1. The builders' account
- Make a second GitHub account, `roma-agent`, with its own email and
  two-factor sign-in. GitHub allows one such machine account per person.
- Invite it to ROMAGroup. Set the org's base permission to Read, then give
  `roma-agent` the **Write** role (not Maintain or Admin) on every repo.
- On claude.ai, connect GitHub while signed in as `roma-agent`, in place of
  your own account, at a moment when no agent is mid-PR. From then on
  every agent acts as it.

## 2. Two GitHub Apps (owned by ROMAGroup, webhook off)
- `roma-review-gate`: Commit statuses read and write; Pull requests read;
  Contents read. Install on all repos.
- `roma-reviewer`: Pull requests read and write; Contents read and write.
  Install on all repos.
- For each, note the Client ID and generate a private key. Keep the key
  file only until step 3, then delete it.

## 3. Pilot repo (Website) first, then each other repo
- Settings > Environments > New `review-gate`. Deployment branches:
  selected, `main` only. Add secret `GATE_APP_KEY` (the gate App's key)
  and variable `GATE_APP_CLIENT_ID`.
- Ask an agent to switch the repo's gate (a one-file PR).
- Branch rule on `main`: require the `review-gate` status, with its source
  set to `roma-review-gate`, plus the existing checks; require a PR with 0
  approvals; no bypass for anyone, admins included.
- Settings > General: allow only squash merging; delete branches
  automatically.

## 4. Once for the org
- GitHub blocks `pull_request_target` in public repos by default since
  2 December 2026. In the org's Actions event policy (GitHub docs: "control
  workflow execution"), allow it only for `.github/workflows/review-gate.yml`.
- In AgentEvals, environment `reviewer` (main only) with the reviewer
  App's key and Client ID, and a Claude plan token from
  `claude setup-token`, when the reviewer job is built.

## What you keep
Your own account stays admin for settings and emergencies. Changing a
rule or key is yours; agents will refuse to do it.
