# What each area covers

| Area | What it is | Where it stands |
|------|-----------|-----------------|
| SourceControl | ROMA's own version control, built for many agents and people at once, with private work encrypted. | Priority 1. Working offline version; no server yet. |
| Dashboard | The studio's internal app: notes, meetings, goals, the people directory, software health. | Priority 2. Working app. |
| AgentEvals | Measures how well agents make games and compares models. | Priority 3. Working harness. |
| JunkMaxxer | Gets the most out of low-spec computers for AI agents that run, build and test code. | Working tool; not yet run on a real low-spec computer. |
| Shared tooling and CI | Checks every repo runs, speed budgets, templates. Lives in this handbook. | Working. |
| Web | The Website and Dashboard's web app. | The Website's purpose isn't decided yet. |
| Engine | ROMA's own game engine. | Not started; not a priority. |
| Games | ROMA will make many different games. One guide covers any game: starting it, code, assets, shipping, and hooking it into the studio's tools. | After the system. Driftlight is the practice game. |
| Studio work | Team, money, compliance, press, sales, marketing, run through the system. | Records live in Dashboard; business features come later. |

Languages (studio lead, 2026-12-18): Rust first. AgentEvals is moving from
Python to Rust so it starts almost instantly. Dashboard uses no
Python, and SourceControl is dropping it. Dashboard's screens are TypeScript; SourceControl's will be Flutter.
JunkMaxxer is written in Go.
Every screen can be read and driven by agents as well as people.

Each area has an agent page with its exact rules. You don't need to read
them; ask an agent, or read the area's repo README.
