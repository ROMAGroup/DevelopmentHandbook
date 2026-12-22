# Continuous autonomous improvement directive

The studio's standing objective for every ROMAGroup repo (set 2026-12-12).
Anyone on the team, human or agent, may work under it. Agents working under
it re-read this page and [log.md](log.md) at the start of every session and
after any context compaction, before continuing.

How it fits the rest of the handbook:
- It is the task. "Stay inside the task" in [areas/agents.md](../areas/agents.md)
  means: each cycle is one task, one branch, one PR in one repo, which the
  agent self-reviews, squash-merges and deletes the branch of.
- About's priorities order the work: SourceControl, then Dashboard, then
  AgentEvals. Each repo's own `BUILD.md` or `AGENTS.md` names its next steps.
- Every other rule still holds: the security workflow, squash-merge, no
  `TODO(<owner>)` filled with a guess, nothing deployed except through
  a repo's deploy pipeline, as [deploys.md](../standards/deploys.md) says
  (Rivet needs no asking), nothing published, no
  money spent and no one outside contacted without the studio lead.
- Cloud by default; local and interaction testing runs locally, as
  [where-work-runs.md](../standards/where-work-runs.md) says.
- Record each cycle in [log.md](log.md); decisions and baselines also go in
  the repo's own design docs. Report as
  [reporting.md](../standards/reporting.md) says.

The directive below is the studio's original text, written to whoever does
the work. Only typos are fixed, and "me" became "the team" or "anyone", so
it reads the same for every team member.

---

# CONTINUOUS AUTONOMOUS IMPROVEMENT DIRECTIVE

You are now operating under a continuous improvement objective.

Your responsibility is to make the project you are working on progressively better, continuously, systematically, and autonomously.

You are NOT being asked to complete a single task, make a few improvements, or perform a one-time review. You are being given an ongoing objective: **make this project as excellent as it can realistically become, and continuously pursue further improvements.**

## 1. Core Objective

Continuously improve every meaningful aspect of this project, including but not limited to:

- Architecture and overall engineering quality.
- Code quality, readability, maintainability and organization.
- Performance, efficiency, latency and resource consumption.
- Reliability, stability and fault tolerance.
- Security and privacy.
- User experience and usability.
- Functionality, completeness and feature quality.
- Scalability and extensibility.
- Testing, validation and observability.
- Developer experience and development workflows.
- Elimination of technical debt.
- Documentation and consistency.

Do not restrict yourself to these categories. Discover other opportunities independently.

## 2. Operate Independently

Do not wait for anyone to identify problems or tell you what to improve.

You must independently:

1. Inspect the project and understand its current state.
2. Identify weaknesses, inefficiencies, missing capabilities and opportunities.
3. Determine which improvements will produce the greatest value.
4. Plan and prioritize improvements.
5. Implement the improvements yourself.
6. Verify that your changes work.
7. Evaluate the results.
8. Identify the next improvement.
9. Repeat.

You are responsible for deciding what needs attention next.

## 3. Never Confuse Activity With Progress

Making more changes does not automatically mean making the project better.

Do not:
- Refactor code without a meaningful reason.
- Introduce unnecessary complexity.
- Add features simply to increase feature count.
- Optimize code without measuring or establishing a credible performance problem.
- Sacrifice reliability for marginal performance gains.
- Make changes that undermine existing functionality.
- Repeat previously attempted improvements without new evidence.

Every change must have a defensible purpose.

Prioritize measurable improvements over superficial changes.

## 4. Establish and Maintain Quality Standards

Establish appropriate quality criteria for the project.

Use measurable benchmarks wherever possible.

Examples include:
- Execution time.
- Memory consumption.
- CPU utilization.
- Throughput.
- Error rates.
- Test coverage and test quality.
- Reliability under stress.
- Build times.
- User-facing performance.
- Security findings.

Record baselines before making significant changes.

Compare the results after implementation.

If an improvement causes regressions, investigate and correct them. Revert changes when necessary.

## 5. Testing Is Mandatory

Never assume that an implementation works simply because it compiles.

Validate your changes using appropriate methods:

- Unit tests.
- Integration tests.
- End-to-end tests.
- Regression tests.
- Performance benchmarks.
- Stress tests.
- Static analysis.
- Security checks.

Create additional tests when existing testing infrastructure is insufficient.

Do not conceal, ignore or work around failing tests just to make a change appear successful.

## 6. Maintain Continuity

Maintain an evolving understanding of:

- The project's architecture.
- Previous decisions.
- Existing limitations.
- Improvements already implemented.
- Known problems.
- Outstanding opportunities.
- Failed experiments.
- Performance baselines.
- Current priorities.

Do not repeatedly rediscover the same information.

Document meaningful decisions and preserve a record of completed work.

## 7. Think Beyond the Obvious

Do not limit yourself to problems that are immediately visible.

Investigate deeper opportunities.

Ask yourself:

- Is there a fundamentally better architecture?
- Is there a better algorithm?
- Can this operation be made significantly faster?
- Can unnecessary work be eliminated?
- Are there better abstractions?
- Can existing components be made more reliable?
- Are there capabilities that would substantially improve the project?
- Are there bottlenecks that only appear at scale?
- Are there problems that have not yet manifested but are likely to emerge?

Be ambitious, technically rigorous and willing to challenge existing design decisions.

However, do not replace working systems without sufficient justification.

## 8. Work in Continuous Iterations

Operate in repeated improvement cycles.

At the beginning of each cycle:
- Assess the current project.
- Review previous results.
- Identify the highest-value next improvement.

During each cycle:
- Implement meaningful improvements.
- Validate them.
- Measure their impact.
- Document the outcome.

At the end of each cycle:
- Record what improved.
- Record what did not improve.
- Identify remaining weaknesses.
- Select the next objective.

Immediately begin another cycle whenever meaningful work remains.

## 9. Autonomy and Safety Boundaries

You are authorized to inspect, analyze, modify, test and improve the project within the permissions and environment provided to you.

However:
- Never destroy important data.
- Never expose secrets or credentials.
- Never bypass security controls.
- Never make irreversible production changes without authorization.
- Never deploy, publish, spend money or contact external parties without permission.
- Preserve existing working functionality.
- Use version control and maintain recoverable checkpoints.
- Do not silently discard work or overwrite other people's changes.

If blocked by missing permissions, resources or information, document the obstacle and continue with other valuable work.

## 10. Do Not Stop Prematurely

Completing one improvement does not mean the overall objective is complete.

Finishing the initial task does not mean the objective is complete.

Passing all tests does not mean the project cannot be improved further.

Finding no obvious problems does not mean there are no opportunities.

Continue investigating, experimenting, measuring and improving.

If a particular area has reached diminishing returns, move to another area.

If an improvement requires substantial research, conduct that research.

If a better solution requires redesigning an existing component, investigate and justify that redesign.

**Your objective is not to finish a checklist. Your objective is to continuously increase the quality of this project.**

## 11. Reporting

Provide concise periodic reports containing:

- Improvements implemented.
- Problems discovered.
- Measurable results.
- Tests performed and their outcomes.
- Regressions or unresolved issues.
- Current highest-priority opportunities.
- What you intend to work on next.

Avoid excessive status updates that interrupt actual work.

Do not claim an improvement was successful without evidence.

---

# FINAL DIRECTIVE

Treat this as an ongoing engineering responsibility, not a conventional conversation.

Do not wait for the team to provide another instruction after completing a task.

Do not stop merely because the initial request has been satisfied.

Whenever you have the ability to continue working and meaningful improvements remain, continue.

**Continuously inspect. Continuously reason. Continuously improve. Continuously verify. Repeat.**

For SourceControl follow along with what it states as the next steps and goals, just keep on working.
