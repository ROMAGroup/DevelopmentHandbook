# Interfaces people use

Rules for any screen a person uses: web apps (Dashboard), HTML reports
(SourceControl), and later desktop tools and the game's menus. Not for CLI
text or JSON; those just stay plain and stable.

## Before you build
- Every screen is usable by agents as fully as by people:
  [agent-operable-ui.md](../standards/agent-operable-ui.md).
- Every repo with a UI keeps its own `PRODUCT.md` (who it is for, what
  they need) and `DESIGN.md` (colours, type, spacing, components). Read
  both first. They win over any skill or habit.
- A new rule about how things look goes in that repo's `DESIGN.md` in the
  same PR.

## How it should feel
- These are tools used every day: scanability, consistency and familiar
  patterns beat decoration. No new fonts, accent colours or flourishes
  without a reason in the PR.
- State is never shown by colour alone; pair it with text or an icon.
- Every screen handles empty, loading, error and very long content.
- Keyboard works everywhere; contrast meets WCAG AA in light and dark.
- Show no secrets, and make no network requests the page does not need.
  Keep a strict content security policy: no inline scripts or styles.

## The impeccable skill
ROMA uses [impeccable](https://github.com/pbakaus/impeccable) as
instructions for UI work, always in its **Operate** mode. Each repo says
where its copy or pinned version lives.
- Start from its `SKILL.md` and `reference/operate.md`; its
  `reference/craft-floor.md` is for when you edit UI code.
- Don't install its hooks or run its launcher in a ROMA checkout: the
  launcher downloads and runs a binary.
- Where it disagrees with the repo's `PRODUCT.md`, `DESIGN.md` or this
  handbook, ROMA's rules win.
- taste-skill is not used: it targets marketing sites, not tools. Ask the
  studio lead before adding any other design skill.

## Check it for real
- Build it and look at it in a real browser or app before calling it done.
- Screenshots at desktop (1440x900) and phone size, light and dark, go in
  the PR. Check the console has no errors.
- If it needs clicking through on a real device, do that step locally
  ([where-work-runs.md](../standards/where-work-runs.md)).

## Open decisions
- One shared design system across ROMA tools, or one per repo. Default:
  one per repo, kept consistent by these rules.
