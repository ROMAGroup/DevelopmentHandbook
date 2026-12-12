# Where work runs

Rule for every agent session on ROMA work, set by Pranav on 2026-12-12.

- **Cloud by default.** Agents work in their cloud session: read, build,
  test and open PRs there.
- **Local when the test needs the PC.** When a change needs local testing
  or interaction testing (a desktop UI, a real OS feature, a device, anything
  the cloud container cannot run), do that step on Pranav's PC:
  1. Pull the latest from the repo into the ROMATechnicalities work folder
     on the PC.
  2. Run the tests there.
  3. Make the edits there too, so the work is not bounced between cloud and
     PC (it wastes time and tokens).
  4. Push from there when done. The PR then follows the usual rules
     (CI green, self-review, squash-merge).
- Never copy work between the two by hand: the repo is the only hand-off.
- If the PC cannot be reached, say so in the PR and the improvement
  [log](log.md), and carry on with work that does not need it.
