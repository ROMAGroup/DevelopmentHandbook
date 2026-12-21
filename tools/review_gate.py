"""Review gate: every PR merges only after a recorded review passes it.
See standards/review-before-merge.md.

    python3 tools/review_gate.py check --repo ROMAGroup/X --pr 12 [--post]
    python3 tools/review_gate.py sweep --repo ROMAGroup/X [--post]
    python3 tools/review_gate.py waiting --repos ROMAGroup/X,ROMAGroup/Y

`check` decides one PR; `sweep` decides every open, non-draft PR in a repo (run on a
schedule, because a review landing in AgentEvals can't trigger a run here);
`--post` sets the commit status `review-gate` on the PR's head, which branch
protection requires. `waiting` is the reviewer's queue: open PRs with no
pass for their head, oldest first, and how long each has waited.

Every PR needs a pass, whatever its size (studio lead, 2026-12-18: "Wait for
review", after Driftlight #21 self-merged a regression under 300 lines). The
one exception is a PR to the ledger that only adds review records
(records_only): it is the review itself, and asking a review of it would
never end. LARGE_LINES still sizes a PR for the description and the queue:
LARGE_SKIP files (lock files, recorded data, pictures) don't count.

An approval is a file in AgentEvals `reviews/approvals/`, named
`<owner>-<repo>-<pr>-<sha12>.json` (lower case), schema
`roma.review-approval/1`. It holds for the head it names, and for a later
head that is exactly that head with main merged in: replayed with git when
the workflow provides a clone (GATE_GIT), otherwise judged by comparing
patches.
The reviewer may be the PR's own session (studio lead, 2026-12-21: "the coding
agent itself can run the reviews and merges"), but its pass counts only when
the record says so with `"review_kind": "same-session"`, and it never clears
another session's `changes-requested`: that lapses only when the PR's changes
are shown to differ from the ones it refused, not when history was rewritten
or git can't tell. A `changes-requested` record keeps the gate red until a
later pass.

Identity mode (standards/agent-identities.md): when REVIEWER_LOGIN is set, the
ledger files are ignored. Only GitHub reviews submitted by that login (the
reviewer's GitHub App, `<slug>[bot]`) count, never one by the PR's author or
a commit's author. GUARDED paths (the gate and CI themselves, identity mode
only) and DEPLOYS paths (a deploy workflow, deploy script or the host's
config: standards/deploys.md) are named in the description of a small PR
that changes them, and never count as review records.
Standard library only.
"""

import argparse
import base64
import datetime as dt
import http.client
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

LARGE_LINES = 300
LARGE_SKIP = re.compile(r"(^|/)(Cargo\.lock|package-lock\.json|yarn\.lock|pnpm-lock\.yaml)$"
                        r"|^results/|^reviews/|\.(png|jpe?g|gif|webp|svg|ppm|ico)$", re.I)
LEDGER = "ROMAGroup/AgentEvals"
APPROVALS = "reviews/approvals"
SCHEMA = "roma.review-approval/1"
CONTEXT = "review-gate"
SAME_SESSION = "same-session"
GUARDED = re.compile(r"^\.github/|^tools/review_gate\.py$")
DEPLOYS = re.compile(r"^deploy/|^fly\.toml$|^\.github/workflows/deploy[^/]*\.ya?ml$")
REVIEW_STATES = {"APPROVED": "pass", "CHANGES_REQUESTED": "changes-requested"}
SESSION = re.compile(r"claude\.ai/code/(session_\w+)|Claude-Session:\s*\S*?(session_\w+)")
API_TRIES = 3
API_ERRORS = (OSError, http.client.HTTPException)


def api(path, method="GET", body=None):
    url = os.environ.get("GITHUB_API_URL", "https://api.github.com") + path
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "roma-review-gate"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    for attempt in range(API_TRIES):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code < 500 or attempt == API_TRIES - 1:
                raise
        except API_ERRORS:
            if attempt == API_TRIES - 1:
                raise
        time.sleep(2 * (attempt + 1))


def pages(path):
    out, page = [], 1
    sep = "&" if "?" in path else "?"
    while True:
        got = api(f"{path}{sep}per_page=100&page={page}") or []
        out += got
        if len(got) < 100:
            return out
        page += 1


# ---------- pure decisions (tested) ----------

def counted_lines(files):
    n = 0
    for f in files:
        if LARGE_SKIP.search(f["filename"]):
            continue
        n += f.get("additions", 0) + f.get("deletions", 0)
        if LARGE_SKIP.search(f.get("previous_filename") or "") and f.get("status") != "added":
            # Moved out of an uncounted path: it was never counted, and GitHub
            # lists only the lines that changed in the move. Its size isn't in
            # the listing, so count it as large.
            n += LARGE_LINES
    return n


def prefix(repo, pr):
    return f"{repo.replace('/', '-').lower()}-{pr}-"


def valid_approval(a, repo, pr):
    """Problems with one approval record; [] when it is well formed."""
    errs = []
    for k, t in (("schema", str), ("repo", str), ("pr", int), ("head_sha", str),
                 ("reviewer", str), ("reviewed_at", str), ("result", str), ("notes", str)):
        if not isinstance(a.get(k), t):
            errs.append(f"`{k}` missing or not {t.__name__}")
    if errs:
        return errs
    if a["schema"] != SCHEMA:
        errs.append(f"schema is not {SCHEMA}")
    if a["repo"].lower() != repo.lower() or a["pr"] != pr:
        errs.append("names another PR")
    if not re.fullmatch(r"[0-9a-f]{40}", a["head_sha"]):
        errs.append("head_sha is not a full commit id")
    if a["result"] not in ("pass", "changes-requested"):
        errs.append("result is not pass or changes-requested")
    # Only a pass is refused for these: ignoring a changes-requested record
    # over its label would let the PR through.
    if a["result"] == "pass":
        if a.get("review_kind", "independent") not in ("independent", SAME_SESSION):
            errs.append(f"review_kind is not independent or {SAME_SESSION}")
        if a.get("review_kind") == SAME_SESSION and not a["notes"].strip():
            errs.append("a same-session pass needs notes on what was run")
    return errs


def guarded(files, identity=True):
    """Changed files the description names: deploy files always, and in
    identity mode also the files that control the gate or CI. Every PR needs
    a pass; these are never review records."""
    def hit(name):
        return DEPLOYS.search(name) or (identity and GUARDED.search(name))
    # A rename is listed under its new name; the old one counts too, or a
    # deploy workflow moved to another name would skip review.
    return sorted(f["filename"] for f in files
                  if hit(f["filename"]) or hit(f.get("previous_filename") or ""))


def records_only(repo, files):
    """True for a PR to the ledger repo that only adds new files under
    reviews/: verdicts and defect records, which are themselves the review.
    Any edit, removal, rename or other file needs a pass like every PR."""
    return bool(files) and repo.lower() == LEDGER.lower() and all(
        f.get("status") == "added" and f["filename"].startswith("reviews/")
        and not f.get("previous_filename") for f in files)


def from_reviews(reviews, reviewer_login):
    """Approval records from GitHub PR reviews submitted by reviewer_login only.
    Comments, dismissed reviews and every other account are ignored."""
    out = []
    for r in reviews:
        login = (r.get("user") or {}).get("login")
        result = REVIEW_STATES.get(r.get("state"))
        if login != reviewer_login or not result or not r.get("commit_id") \
                or not r.get("submitted_at"):
            continue
        out.append({"head_sha": r["commit_id"], "reviewer": login,
                    "reviewed_at": r["submitted_at"], "result": result})
    return out


def logins_of(pr, commits):
    """GitHub accounts that wrote the PR: its opener and every commit's author
    and committer (GitHub's own web-flow committer excepted)."""
    people = [(pr.get("user") or {}).get("login")]
    for c in commits:
        people += [(c.get("author") or {}).get("login"), (c.get("committer") or {}).get("login")]
    return {p for p in people if p and p != "web-flow"}


def bots_only(pr, commits):
    """True when a bot opened the PR and wrote and committed every commit, so
    no agent session could have written any of it."""
    who = logins_of(pr, commits)
    return bool(who) and all(w.endswith("[bot]") for w in who) and all(
        (c.get("author") or {}).get("login") for c in commits)


def reviewer_id(reviewer):
    """The session id in a `reviewer` field however it is written (bare id,
    link or trailer); a GitHub login as it is."""
    m = re.search(r"session_\w+", reviewer)
    return m.group(0) if m else reviewer.strip()


def standing(records, head, merges_only_since, changed_since):
    """The record that holds for `head`: the latest one on it, or else the
    latest one on an earlier head that still applies. A pass applies when
    only main was merged in since; a refusal until the changes are shown to
    differ. None when every record is about other changes."""
    def applies(a):
        return merges_only_since(a["head_sha"]) or (
            a["result"] != "pass" and not changed_since(a["head_sha"]))
    by_time = sorted(records, key=lambda a: a["reviewed_at"])
    on_head = [a for a in by_time if a["head_sha"] == head]
    if on_head:
        return on_head[-1]
    return next((a for a in reversed(by_time) if applies(a)), None)


def decide(lines, head, approvals, authors, merges_only_since, guards=(), records=False,
           changed_since=lambda sha: False):
    """(state, description). Every PR needs a pass on its head, whatever its
    size. approvals: records for this PR. authors: the PR's sessions, or its
    GitHub logins in identity mode. merges_only_since(sha): True when the PR
    changes the same as it did at sha (only main merged in). changed_since(sha):
    True only on proof that the PR's own changes differ from sha's. guards: changed
    GUARDED or DEPLOYS files, named in a small PR's description. records: the
    PR only adds review records to the ledger (records_only)."""
    if records and not guards:
        return "success", "only adds review records: they are the review"
    if not authors:
        # Nothing to tell the author's own pass from another session's, so no
        # pass can count (DevelopmentHandbook #76: an empty set let any in).
        return "pending", "no author session: add a Claude-Session line to the commits and description"
    what = f"changes {guards[0]}" if guards and lines < LARGE_LINES else f"{lines} lines"
    same, other, unmarked = [], [], 0
    for a in approvals:
        own = reviewer_id(a["reviewer"]) in authors
        marked = a.get("review_kind") == SAME_SESSION
        if own and a["result"] == "pass" and not marked:
            unmarked += 1  # a self-review must say it is one
        else:
            # The mark weakens only a pass: on another session's refusal it
            # is a mistake, and must not let the author clear it.
            (same if own or (marked and a["result"] == "pass") else other).append(a)
    if unmarked and not same and not other:
        return "pending", f"the PR's own session or account passed it without review_kind {SAME_SESSION}"
    s, o = (standing(r, head, merges_only_since, changed_since) for r in (same, other))
    # Another session's verdict on these changes outranks the author's own
    # pass; the author's own changes-requested holds until a later verdict.
    a = o if o and (not s or s["result"] == "pass" or s["reviewed_at"] < o["reviewed_at"]) else s
    if a:
        by = a["reviewer"][:24]
        if a["result"] != "pass":
            return "failure", f"changes requested by {by}: fix, then review again"
        kind = "same-session review " if a in same else ""
        if a["head_sha"] == head:
            return "success", f"{what}: passed by {kind}{by}"
        return "success", f"{what}: passed at {a['head_sha'][:7]} by {kind}{by}; only merges since"
    if same or other:
        return "pending", f"{what}: new commits since the review; needs another pass"
    return "pending", f"{what}: waiting for review"


def sessions_of(pr, commits):
    text = (pr.get("body") or "") + "\n" + "\n".join(c["commit"]["message"] for c in commits)
    return {a or b for a, b in SESSION.findall(text)}


# ---------- GitHub ----------

class LedgerIncomplete(Exception):
    """GitHub cut the ledger's file list short, so a verdict may be missing."""


def approvals_for(repo, pr):
    # The git trees API lists a directory whole up to 100,000 entries and says
    # when it cut the list; the contents API stops at 1,000 without saying so.
    # A cut list could hide a changes-requested verdict, so it fails closed.
    tree = api(f"/repos/{LEDGER}/git/trees/HEAD:{APPROVALS}") or {}
    if tree.get("truncated"):
        raise LedgerIncomplete(f"{LEDGER} {APPROVALS} listing was cut short")
    out = []
    for f in tree.get("tree", []):
        name = f["path"]
        if f.get("type") == "blob" and name.startswith(prefix(repo, pr)) and name.endswith(".json"):
            blob = api(f"/repos/{LEDGER}/git/blobs/{f['sha']}")
            if blob is None:
                # Listed but unreadable: it may be the changes-requested verdict.
                raise LedgerIncomplete(f"{LEDGER} {APPROVALS}/{name} is listed but can't be read")
            try:
                a = json.loads(base64.b64decode(blob.get("content", "")))
            except ValueError:
                print(f"::warning::{name}: not JSON, ignored")
                continue
            errs = valid_approval(a, repo, pr)
            if errs:
                print(f"::warning::{name}: ignored: {'; '.join(errs)}")
            else:
                out.append(a)
    return out


def changes(files):
    """What a PR changes, file by file: its added and removed lines, hunk by
    hunk, without positions or unchanged context lines. Merging main moves
    hunks and can edit the context lines around them; neither is the PR's own
    change, so neither resets a review. Files with no patch (binary or too
    big) are compared by content. Limit: an added line moved elsewhere in the
    same hunk structure by a hand-edited merge is not seen."""
    def own(patch):
        return tuple("@@" if ln.startswith("@@") else ln
                     for ln in patch.splitlines() if ln.startswith(("@@", "+", "-")))
    return sorted((f["filename"], f.get("previous_filename") or "", f.get("status", ""),
                   own(f["patch"]) if "patch" in f else f.get("sha")) for f in files)


def same_changes(repo, base, sha, files):
    """True when the PR at `sha` changed exactly what it changes now (files).
    Counting commit parents is not enough: a merge commit can carry any
    change, and merging main brings main's own one-parent commits along."""
    cmp = api(f"/repos/{repo}/compare/{base}...{sha}")
    if not cmp or len(cmp.get("files") or []) >= 300 or len(files) >= 300:
        return False  # compare lists at most 300 files: can't tell, so no
    return changes(cmp["files"]) == changes(files)


def proven_changed(repo, base, sha, files):
    """True only when the PR's own added and removed lines are shown to
    differ from what they were at `sha`, so a refusal of `sha` may lapse.
    GitHub still compares a commit that was force-pushed away. Whatever it
    can't show (no answer, a cut list, a file with no patch) proves nothing."""
    cmp = api(f"/repos/{repo}/compare/{base}...{sha}")
    if not cmp or not cmp.get("files") or len(cmp["files"]) >= 300 or len(files) >= 300:
        return False

    def own(listed):
        # Without the hunk marks: main can split or join the PR's hunks.
        return {f["filename"]: [ln for ln in f["patch"].splitlines() if ln.startswith(("+", "-"))]
                if "patch" in f else None for f in listed}
    then, now = own(cmp["files"]), own(files)
    return then.keys() != now.keys() or any(
        then[n] is not None and now[n] is not None and then[n] != now[n] for n in now)


EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def git(gitdir, *args):
    # Attributes come from the empty tree, never the checkout (the PR's merge
    # ref): a `.gitattributes` the PR adds could otherwise pick a merge
    # driver such as `union` that makes a conflict merge cleanly (RG-5).
    return subprocess.run(["git", "-C", gitdir, f"--attr-source={EMPTY_TREE}", *args],
                          capture_output=True, text=True, timeout=120)


def fetched(gitdir, n, base, head):
    """Fetches the base branch and the PR into refs/gate/. False when that
    fails or the PR has moved past `head`."""
    f = git(gitdir, "fetch", "-q", "--no-tags", "origin",
            f"+refs/heads/{base}:refs/gate/base", f"+refs/pull/{n}/head:refs/gate/head")
    return f.returncode == 0 and git(gitdir, "rev-parse", "refs/gate/head").stdout.strip() == head


def replayed_is_head(gitdir, n, base, reviewed, head):
    """Whether `head` is exactly `reviewed` with main merged in, and nothing
    else. Merges `reviewed` with the newest main commit `head` contains (git
    merge-tree) and compares the result's tree with `head`'s. An extra
    edit, a conflict that needed resolving, or a commit after the review
    makes them differ, so the pass does not hold. Patches are not compared,
    so a merge of main that only moved the PR's hunks keeps the pass, which
    the patch comparison could not tell apart. None: git cannot tell (no
    clone, an old git, the PR moved meanwhile); the caller then falls back
    to comparing patches."""
    if not gitdir:
        return None
    try:
        if not fetched(gitdir, n, base, head):
            return None
        if git(gitdir, "merge-base", "--is-ancestor", reviewed, head).returncode != 0:
            return False  # history rewritten since the review, or unknown commit
        bases = git(gitdir, "merge-base", "--all", head, "refs/gate/base").stdout.split()
        if len(bases) != 1:
            # Several merge bases (main's commits merged in more than one
            # way, one perhaps with `-s ours`): one base would hide what the
            # others dropped (RG-1). Not replayable, so no carry-over.
            return False
        mx = bases[0]

        def tree(c):
            t = git(gitdir, "rev-parse", "--verify", f"{c}^{{tree}}")
            if t.returncode != 0 or not t.stdout.strip():
                raise subprocess.SubprocessError(f"no tree for {c}")
            return t.stdout.strip()
        if git(gitdir, "merge-base", "--is-ancestor", mx, reviewed).returncode == 0:
            return tree(head) == tree(reviewed)  # no main brought in since
        m = git(gitdir, "merge-tree", "--write-tree", reviewed, mx)
        if m.returncode == 1:
            return False  # a conflict: its resolution is new work to review
        if m.returncode != 0:
            return None
        return m.stdout.splitlines()[0].strip() == tree(head)
    except (OSError, subprocess.SubprocessError, IndexError):
        return None


def main_merges(gitdir, n, base, default, head, commits):
    """The PR's commits that merge main in and add nothing of their own, so
    whoever pressed "Update branch" is not one of the PR's authors. Such a
    commit has two parents, the second one already on main, and its tree is
    exactly what git makes of merging the two. An edit slipped into the
    merge, a resolved conflict, `-s ours`, a merge of any other branch, or
    anything git can't confirm is an ordinary commit with an author."""
    shas = [c["sha"] for c in commits if len(c.get("parents") or []) > 1]
    if not shas or not gitdir or base != default:
        return set()
    out = set()
    try:
        if not fetched(gitdir, n, base, head):
            return set()
        for sha in shas:
            ids = git(gitdir, "rev-list", "--parents", "-n1", sha).stdout.split()
            if len(ids) != 3 or ids[0] != sha:
                continue
            if git(gitdir, "merge-base", "--is-ancestor", ids[2], "refs/gate/base").returncode != 0:
                continue
            m = git(gitdir, "merge-tree", "--write-tree", ids[1], ids[2])
            tree = git(gitdir, "rev-parse", "--verify", f"{sha}^{{tree}}")
            if m.returncode == 0 and tree.returncode == 0 and tree.stdout.strip() \
                    and m.stdout.split("\n")[0].strip() == tree.stdout.strip():
                out.add(sha)
    except (OSError, subprocess.SubprocessError):
        return set()
    return out


def merges_only_since(repo, n, base, default, reviewed, head, files):
    """Whether a pass for `reviewed` still holds for `head`. Only for a PR
    into the repository's default branch: a PR's base can be retargeted to a
    branch its author made, which would make anything count as "main"
    (RG-2). With a clone, git decides, and when git cannot tell the pass does
    not hold: a moved head or a timeout must not drop the gate to the weaker
    patch comparison (RG-3, RG-4). The patches decide only with no clone."""
    if base != default:
        return False
    gitdir = os.environ.get("GATE_GIT", "")
    if gitdir:
        return bool(replayed_is_head(gitdir, n, base, reviewed, head))
    print(f"::warning::{repo}#{n}: no clone (GATE_GIT), so a pass carries over "
          "by comparing patches")
    return same_changes(repo, base, reviewed, files)


def check(repo, n, post=False, quiet=False):
    pr = api(f"/repos/{repo}/pulls/{n}")
    head = pr["head"]["sha"]
    files = pages(f"/repos/{repo}/pulls/{n}/files")
    lines = counted_lines(files)
    commits = pages(f"/repos/{repo}/pulls/{n}/commits")
    reviewer = os.environ.get("REVIEWER_LOGIN", "").strip()
    guards = guarded(files, identity=bool(reviewer))
    # Ledger mode only: in identity mode a pass is a GitHub review, so no
    # record PR loops. And only when the listing is whole: GitHub lists at
    # most 3000 files, so a longer PR could hide a code change after 3000
    # added records. An unknown count is not whole either.
    records = (not reviewer and records_only(repo, files)
               and pr.get("changed_files") == len(files))
    base = pr["base"]["ref"]
    default = (pr["base"].get("repo") or {}).get("default_branch") or "main"
    state = None
    if reviewer:
        authors = logins_of(pr, commits)
        apps = [] if records else from_reviews(pages(f"/repos/{repo}/pulls/{n}/reviews"), reviewer)
    else:
        authors = sessions_of(pr, commits)
        # GitHub lists at most 250 commits: past that, one could hide.
        if not authors and pr.get("commits") == len(commits):
            # A bot's PR (Dependabot) has no session; its accounts stand in.
            # Merging main into it adds no author (main_merges).
            pure = main_merges(os.environ.get("GATE_GIT", ""), n, base, default, head, commits)
            written = [c for c in commits if c.get("sha") not in pure]
            if bots_only(pr, written):
                authors = logins_of(pr, written)
        try:
            apps = [] if records else approvals_for(repo, n)
        except LedgerIncomplete:
            # Posted, not raised: an error would leave the head with no fresh status.
            state, desc = "pending", "can't read every review record: the ledger listing was cut short"
    if state is None:
        state, desc = decide(lines, head, apps, authors,
                             lambda s: merges_only_since(repo, n, base, default, s, head, files),
                             guards, records,
                             lambda s: proven_changed(repo, base, s, files))
    print(f"{repo}#{n} {head[:7]}: {state}: {desc}", file=sys.stderr if quiet else sys.stdout)
    if post:
        api(f"/repos/{repo}/statuses/{head}", "POST",
            {"state": state, "context": CONTEXT, "description": desc[:140],
             "target_url": "https://github.com/ROMAGroup/DevelopmentHandbook/blob/main/"
                           "standards/review-before-merge.md"})
    return state, lines, pr


def hours_open(pr, now):
    t = dt.datetime.fromisoformat(pr["created_at"].replace("Z", "+00:00"))
    return round((now - t).total_seconds() / 3600, 1)


def waiting(repos, post=False, as_json=False):
    now = dt.datetime.now(dt.timezone.utc)
    rows, failed = [], []
    for repo in repos:
        for pr in pages(f"/repos/{repo}/pulls?state=open"):
            if pr.get("draft"):
                continue
            try:
                state, lines, _ = (check(repo, pr["number"], post, quiet=True) if as_json
                                   else check(repo, pr["number"], post))
            except Exception as e:  # one PR's error must not leave the rest stale
                print(f"::error::{repo}#{pr['number']}: {type(e).__name__}: {e}")
                failed.append(f"{repo}#{pr['number']}")
                continue
            if state == "pending":
                rows.append((hours_open(pr, now), repo, pr["number"], lines, pr["title"][:70]))
    rows.sort(reverse=True)
    if as_json:
        # The review request reviewers' watches read: one entry per PR that
        # waits for a pass on its current head, oldest first.
        print(json.dumps([{"repo": r, "pr": n, "lines": ln, "hours": h, "title": t,
                           "url": f"https://github.com/{r}/pull/{n}"}
                          for h, r, n, ln, t in rows]))
        if failed:
            raise SystemExit("review gate errored on " + ", ".join(failed))
        return rows
    print("\nWaiting for review (oldest first):" if rows else "\nNothing waiting.")
    for h, repo, n, lines, title in rows:
        print(f"  {h:>6} h  {repo}#{n}  {lines} lines  {title}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary and rows:
        with open(summary, "a") as f:
            f.write("| Waiting | PR | Lines |\n|---|---|---|\n")
            f.writelines(f"| {h} h | {r}#{n} | {ln} |\n" for h, r, n, ln, _ in rows)
    if failed:
        raise SystemExit("review gate errored on " + ", ".join(failed))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["check", "sweep", "waiting"])
    ap.add_argument("--repo")
    ap.add_argument("--repos", help="comma-separated, for waiting")
    ap.add_argument("--pr", type=int)
    ap.add_argument("--post", action="store_true", help="set the review-gate commit status")
    ap.add_argument("--json", action="store_true",
                    help="waiting: print the queue as JSON, for reviewers' watches")
    a = ap.parse_args()
    if a.action == "check":
        check(a.repo, a.pr, a.post)
    elif a.action == "sweep":
        waiting([a.repo], a.post)
    else:
        waiting((a.repos or a.repo).split(","), as_json=a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
