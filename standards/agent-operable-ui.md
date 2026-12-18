# Screens agents can use

Every ROMA screen must be watchable, simulatable, operable, runnable,
readable and parseable by bots and AI agents, as fully as by people
(studio lead, 2026-12-18). This page says what each word means and how
each stack meets it. Applies to Dashboard (web) and SourceControl
(Flutter) now, and to every later screen.

## The six properties
| Word | Means | Web (Dashboard) | Flutter (SourceControl) |
|---|---|---|---|
| Readable | Every visible fact and control has a role, a label and a stable id. | Semantic HTML, ARIA names, `data-testid` on every control and list row. | `Semantics` with `label` and `identifier` on every widget that shows a fact or acts. |
| Parseable | The whole screen's state is one JSON document: route, items, selection, errors, enabled actions. | The app's agent-state function, read through the test driver. | A debug service extension `ext.roma.state`, and `--dump-state` in headless mode. |
| Operable | Every action works by id or role, never by pixel position. | Playwright by role or test id; every action also has an API call. | `integration_test` finders by key or semantics id; every action also has an `sc` command. |
| Watchable | Actions, state changes and errors stream as JSON lines an agent can follow. | Event log to the console in test builds; screenshots on demand. | Event log to stderr or a file; screenshots on demand. |
| Simulatable | Runs on fake data and a fake clock, the same way each time. | `seed-demo` data and a fixed clock in tests. | Widget tests on fake data and a fake clock, with golden images. |
| Runnable | Starts headless with one command, in CI and in a container, with no GPU. | Built app plus headless Chromium. | `flutter test` headless; the Linux desktop build under Xvfb. |

## Rules
- Logic lives below the UI. The screen only shows state and sends
  actions; the same actions exist without it (API or CLI).
- A new control or screen without an id, a label and its place in the
  state dump is not done. Each repo's CI is to fail when any
  control lacks one; no repo has that check yet.
- Each screen has at least one agent-driven test that changes something
  through the driver and checks the state dump, not pixels.
- The state dump and event log are versioned (`roma.ui-state/1`) and
  never hold secrets or private file contents.
- Release builds are compiled ahead of time (Flutter release mode, built
  web assets). Debug-only hooks stay out of release, or are off by default
  and read-only.
- Speed and memory still count: the budgets in each repo's UI docs hold.

## Open decisions
- How SourceControl's Flutter UI talks to `sc`. Default: `sc`'s JSON
  output over a child process; FFI only if measured too slow.
- Whether release builds keep a read-only state dump. Default: yes, off
  unless started with `--agent`.
