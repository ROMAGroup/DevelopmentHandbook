# Making a game at ROMA

ROMA will make many different games, of every size. The same process works
for any of them.

## Starting one
1. The studio lead approves the game and picks its engine.
2. Someone writes a one-page brief: the pitch, 3 to 5 pillars (what every
   feature must support), what it is not, who it's for, its size and
   platforms. Anything unannounced stays outside GitHub, because every repo
   is public.
3. An agent creates the game's repo from the handbook's game template and
   gets a first build and test running.
4. First goal: an ugly but playable core loop, then a playtest to see if it
   feels like the brief. Content and polish come after.

## How the work goes
- Agents write most of the code and tests. Rules, saving and loading are
  tested automatically; tuning numbers live in data files so anyone can
  change them without rebuilding.
- An automated playtest plays many matches with bots and with random
  button presses, checking that nothing is lost, stuck or out of sync. It
  can show the game works; only a person can say it is fun, and nothing is
  called playable until a person has played it.
- Feel, visuals and audio need people. Changes come with a clip or
  screenshot. Try them on a real machine and say what you think.
- Art and audio: put game-ready exports in the repo, keep source files
  outside Git for now, and credit every outside asset.

## Playtests and release
- Each playtest has a question, a build number and written results.
- Outside playtesters and anything public (store pages, builds, trailers)
  need the studio lead's go-ahead. Agents never publish.

## The studio's tools
- **Dashboard** tracks the game: its team, milestones, playtests, and the
  health of every build.
- **SourceControl** is being built to host games, with private work
  encrypted. Games start on GitHub and move over when it's ready.
- **AgentEvals** shows which agents are good at which game tasks.
