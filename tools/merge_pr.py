"""Squash-merge a PR only when every rule for merging holds.
See standards/review-before-merge.md.

    python3 tools/merge_pr.py --repo ROMAGroup/X --pr 12 [--record <file>] [--dry-run]

The only way an agent merges. GitHub does not stop a wrong merge by itself:
agents act as an admin account, which some repos' branch rules let past
(AgentEvals #291 merged while behind `main`, 2026-12-21), and some repos
have no rules. Refuses (exit 1, saying why) unless:
- the PR is open, not a draft, and its head contains the base branch's
  current tip (merge `main` in first);
- every check run on the head has finished with success, neutral or
  skipped, every check the base branch requires is there (a check that
  hasn't started yet is not a pass), and at least one of the repo's own
  workflow checks succeeded: `[skip ci]`, or a repo with no required
  checks, leaves only the gate's job and other Apps' notes;
- every commit status on the head is `success`, `review-gate` included.
  The gate's job finishing green is not enough: it posts the status
  `review-gate`, which stays `pending` until a review of the head is
  recorded as a pass. Two PRs were once merged on a green job and a
  pending status (SourceControl #32 and #33, 2026-12-12); this tool exists
  so that cannot happen again;
- the gate says yes when asked again now, from the records in AgentEvals: a
  refusal recorded after the status went green doesn't change the status
  until something runs the gate;
- the description answers every open PR that Rivet's passport says this one
  may collide with (studio lead, 2026-12-22: "are u using it, because u
  should be"). A line that starts with `Rivet:`, names the PR and says what
  you did about it is an answer; pasted counts are not, and a clean passport
  asks for nothing.
It also prints which changed files Rivet found no test for, and says so when
Rivet has posted nothing. Neither refuses: on 34 PRs of 2026-12-21 and 22,
11 had such files, nearly all tested by running the program. It can't see
whether a test Rivet named was run.
Then it squash-merges and deletes the branch.

With `--record`, the review's record goes in first, in the same command: its
claims are checked (review_record.py), it is merged into AgentEvals by a PR of
its own, and the gate is started on this PR and waited for. Before, those were
four steps in two or three sessions: a median of 8 minutes, and about 2
million tokens in a session that did only the merging (2026-12-26).

A PR that only adds review records is brought up to date by the tool itself:
each such merge puts the others behind, so it updates the branch, waits for
the checks and merges in one go. Pull before you push to that branch again.
Uses `gh api`; standard library only.
"""

import argparse
import base64
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import review_gate  # noqa: E402
import review_record  # noqa: E402

OK_CONCLUSIONS = {"success", "neutral", "skipped"}
PASSPORT = "Rivet: Change Passport"
REMOTE = "https://github.com/{}"
WAIT, POLL = 600, 10  # seconds for a record-only PR's checks, and between looks
GATE_WAIT = 240


def twins(checks: list, runs: list) -> set:
    """The ids of the cancelled checks that say nothing, because the same job of
    the same workflow, started by the same event, passed on this head. `runs`
    are the head's workflow runs; a check of none of them has no twin.

    GitHub sometimes starts a workflow twice for one push, and the later run
    cancels the earlier: SourceControl #156 and #161 then ran it all again. A
    job of another workflow may have the same name and do something else."""
    of = {r.get("check_suite_id"): (r.get("path"), r.get("event")) for r in runs if r.get("path") and r.get("event")}

    def job(c):
        run = of.get((c.get("check_suite") or {}).get("id"))
        return run and (c.get("name"), *run)
    passed = {job(c) for c in checks if c.get("status") == "completed" and c.get("conclusion") == "success"} - {None}
    return {c.get("id") for c in checks if c.get("conclusion") == "cancelled" and job(c) in passed}


def blockers(pr: dict, checks: list, statuses: list, behind_by: int, required=()) -> list:
    """Every reason this PR may not merge now; empty means it may."""
    out = []
    if pr.get("state") != "open":
        out.append(f"the PR is {pr.get('state')}")
    if pr.get("draft"):
        out.append("the PR is a draft")
    if behind_by > 0:
        out.append(f"the head is {behind_by} commit(s) behind the base: merge it in and re-run the checks")
    if not any(c.get("conclusion") == "success" and (c.get("app") or {}).get("slug") == "github-actions"
               and "review-gate" not in (c.get("name") or "") for c in checks):
        out.append("none of the repo's own checks has passed on the head")
    for c in checks:
        if c.get("status") != "completed":
            out.append(f"check {c.get('name')} is {c.get('status')}")
        elif c.get("conclusion") not in OK_CONCLUSIONS:
            out.append(f"check {c.get('name')} ended {c.get('conclusion')}")
    if not any(s.get("context") == "review-gate" for s in statuses):
        out.append("no review-gate status on the head yet")
    seen = {c.get("name") for c in checks} | {s.get("context") for s in statuses}
    out += [f"required check {name} has not started" for name in required
            if name not in seen and name != "review-gate"]
    for s in statuses:
        if s.get("state") != "success":
            desc = s.get("description") or ""
            out.append(f"status {s.get('context')} is {s.get('state')}: {desc}".rstrip(": "))
    return out


def rivet_says(summary: str) -> tuple:
    """(what it says about each open PR this one may collide with, by number;
    notes to print). Reads the text of Rivet's check run, whose form Rivet's
    INTERFACES.md promises."""
    collisions, notes, section = {}, [], ""
    for line in summary.splitlines():
        if line.startswith("### "):
            section = line[4:].strip()
        if not line.startswith("- "):
            continue
        text = html.unescape(re.sub(r"\\(.)", r"\1", line[2:]))
        if section == "Possible collisions with open changes":
            n = re.match(r"#(\d+) ", text)
            if n:
                collisions[int(n[1])] = text
            elif text.startswith("...and "):
                notes.append(f"{text[3:]} possible collisions that its passport doesn't list")
        elif section == "What Rivet could not determine" and text.startswith("No test file imports"):
            notes.append(text)
    return collisions, notes


def answered(n: int, body: str) -> bool:
    """Whether a `Rivet:` line of the description names PR `n` and says
    something about it: three words or more, not counting `<...>`."""
    for line in re.sub(r"<!--.*?-->", "", body, flags=re.S).splitlines():
        m = re.match(r"[\W\dx]*rivet\W*:(.*)", line, re.I)
        if not m or not re.search(rf"((?<!\w)#|/pull/){n}(?!\d)", m[1]):
            continue
        if len(re.findall(r"[^\W\d_]{2,}", re.sub(r"<[^>]*>|\S*[#/]\S*", "", m[1]))) >= 3:
            return True
    return False


def latest_statuses(raw: list) -> list:
    """The newest status per context (the API lists every one ever set).
    Ties on the timestamp (one-second resolution) go to the higher id."""
    seen = {}
    for s in sorted(raw, key=lambda s: (s.get("updated_at") or s.get("created_at") or "",
                                        s.get("id") or 0)):
        seen[s.get("context")] = s
    return list(seen.values())


def gh(*args: str) -> object:
    out = subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True)
    return json.loads(out.stdout) if out.stdout.strip() else None


def gate_now(repo: str, n: int) -> str:
    """The gate's state decided again now, posting nothing; it prints why to
    stderr. It needs a clone to replay merges of main, as its workflow has."""
    def api(path, method="GET", body=None):
        if method != "GET":
            raise ValueError("read only")
        out = subprocess.run(["gh", "api", path.lstrip("/")], capture_output=True, text=True)
        if out.returncode != 0:
            if "HTTP 404" in out.stderr:
                return None
            raise subprocess.CalledProcessError(out.returncode, "gh api", out.stdout, out.stderr)
        return json.loads(out.stdout)

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "clone", "-q", "--bare", REMOTE.format(repo), tmp], check=True)
        old_api, old_git = review_gate.api, os.environ.get("GATE_GIT")
        review_gate.api, os.environ["GATE_GIT"] = api, tmp
        try:
            return review_gate.check(repo, n, quiet=True)[0]
        finally:
            review_gate.api = old_api
            os.environ.pop("GATE_GIT")
            if old_git is not None:
                os.environ["GATE_GIT"] = old_git


def hopeless(pr: dict, checks: list, statuses: list) -> bool:
    """Whether waiting can't make this PR mergeable. A cancelled check says
    nothing: updating the branch cancels those of the old head."""
    return (pr.get("state") != "open" or bool(pr.get("draft"))
            or any(c.get("status") == "completed" and c.get("conclusion") not in OK_CONCLUSIONS | {"cancelled"}
                   for c in checks)
            or any(s.get("state") not in ("success", "pending") for s in statuses))


def records_only(repo: str, n: int) -> bool:
    """Whether the PR only adds review records. A full page of files doesn't
    count: there may be more."""
    if repo.lower() != review_gate.LEDGER.lower():
        return False
    files = gh(f"repos/{repo}/pulls/{n}/files?per_page=100")
    return len(files) < 100 and review_gate.records_only(repo, files)


def look(repo: str, n: int) -> tuple:
    """(PR, reasons it may not merge now, commits behind, whether waiting
    can help)."""
    pr = gh(f"repos/{repo}/pulls/{n}")
    head, base = pr["head"]["sha"], pr["base"]["ref"]
    records = records_only(repo, n)
    checks = gh(f"repos/{repo}/commits/{head}/check-runs?per_page=100")["check_runs"]
    if any(c.get("conclusion") == "cancelled" for c in checks):
        idle = twins(checks, gh(f"repos/{repo}/actions/runs?head_sha={head}&per_page=100")["workflow_runs"])
        checks = [c for c in checks if c.get("id") not in idle]
    statuses = latest_statuses(gh(f"repos/{repo}/commits/{head}/statuses?per_page=100"))
    behind = int(gh(f"repos/{repo}/compare/{base}...{head}")["behind_by"])
    rules = (gh(f"repos/{repo}/branches/{base}").get("protection") or {}).get("required_status_checks") or {}
    why = blockers(pr, checks, statuses, behind, rules.get("contexts") or [])
    if not records:
        why += unanswered(repo, pr, checks)
    if not why:
        state = gate_now(repo, n)
        if state != "success":
            why = [f"review-gate, asked again now, is {state} (the reason is above)"]
    return pr, why, behind, records and not hopeless(pr, checks, statuses)


def unanswered(repo: str, pr: dict, checks: list) -> list:
    """The collisions Rivet sees for this head that the description doesn't
    answer. A PR it named that has closed since needs no answer."""
    posted = [c for c in checks if c.get("name") == PASSPORT]
    if not posted:
        print("note: Rivet has not posted its passport on this head")
        return []
    collisions, notes = rivet_says(
        (max(posted, key=lambda c: c.get("id") or 0).get("output") or {}).get("summary") or "")
    for note in notes:
        print(f"note: Rivet says: {note}")
    return [f"Rivet sees a possible collision with {says[:160]}. Settle it, then add a line "
            f"`Rivet: #{n}: <what you did, in three words or more>` to the description"
            for n, says in collisions.items()
            if not answered(n, pr.get("body") or "") and gh(f"repos/{repo}/pulls/{n}").get("state") == "open"]


def found(path: str):
    """What GitHub answers, or None when there is no such thing."""
    try:
        return gh(path)
    except subprocess.CalledProcessError as e:
        if "HTTP 404" in (e.stderr or ""):
            return None
        raise


def put_record(path: Path, repo: str, n: int, branch: str) -> int:
    """Opens the PR that adds the record to AgentEvals, on `branch`, and
    returns its number; 0 when `main` has the record. Refuses with the reason."""
    ledger = review_gate.LEDGER
    rec = json.loads(path.read_text(encoding="utf-8"))
    if (rec.get("repo"), rec.get("pr")) != (repo, n):
        raise SystemExit(f"{path.name} is about {rec.get('repo')}#{rec.get('pr')}, not {repo}#{n}")
    wrong = review_record.problems(rec)
    if wrong:
        raise SystemExit("\n  - ".join([f"{path.name} says what doesn't hold:", *wrong]))
    file = f"{review_gate.APPROVALS}/{review_record.file_name(rec)}"
    text = path.read_bytes()
    there = found(f"repos/{ledger}/contents/{file}?ref=main")
    if there:
        if base64.b64decode(there["content"]) == text:
            return 0
        raise SystemExit(f"{ledger} has another {file}: records are never edited")
    owner = ledger.split("/")[0]
    for pr in gh(f"repos/{ledger}/pulls?state=open&head={owner}:{branch}"):
        same = found(f"repos/{ledger}/contents/{file}?ref={branch}")
        if same and base64.b64decode(same["content"]) == text and records_only(ledger, pr["number"]):
            return pr["number"]  # an earlier try got this far
        raise SystemExit(f"{ledger}#{pr['number']} is open from {branch}: merge it first, or give --record-branch")
    if found(f"repos/{ledger}/git/ref/heads/{branch}"):
        ahead = gh(f"repos/{ledger}/compare/main...{branch}")["ahead_by"]
        if ahead:
            raise SystemExit(f"{branch} in {ledger} has {ahead} commit(s) that main hasn't: give --record-branch")
    verdict = "passes" if rec["result"] == "pass" else "needs changes"
    title = f"Review record: {repo.split('/')[1]} #{n} {verdict} at {rec['head_sha'][:8]}"
    session = f"Claude-Session: https://claude.ai/code/{review_gate.reviewer_id(rec['reviewer'])}"
    push_file(ledger, branch, file, text, f"{title}\n\n{session}")
    return gh("-X", "POST", f"repos/{ledger}/pulls", "-f", f"title={title}", "-f", f"head={branch}", "-f", "base=main",
              "-f", f"body=Only adds the record. Its claims were checked by review_record.py.\n\n{session}")["number"]


def push_file(repo: str, branch: str, file: str, text: bytes, message: str) -> None:
    """Commits one new file on top of `main` and pushes it to `branch`. With
    git, because a cloud session may not make a branch through the API."""
    with tempfile.TemporaryDirectory() as tmp:
        def git(*args):
            subprocess.run(["git", "-C", tmp, *args], check=True, capture_output=True, text=True)
        subprocess.run(["git", "clone", "-q", "--single-branch", "--branch=main", "--no-tags", REMOTE.format(repo), tmp],
                       check=True, capture_output=True, text=True)
        path = Path(tmp) / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text)
        git("add", "--", file)
        git("commit", "-q", "-m", message)
        git("push", "-q", "origin", f"HEAD:refs/heads/{branch}")


def ask_gate(repo: str, n: int, passed: bool) -> None:
    """Starts the gate on `repo` and waits for its word on the PR's head,
    unless it has already said yes to a pass."""
    def said():
        head = gh(f"repos/{repo}/pulls/{n}")["head"]["sha"]
        return next((s for s in latest_statuses(gh(f"repos/{repo}/commits/{head}/statuses?per_page=100"))
                     if s.get("context") == review_gate.CONTEXT), {})
    before = said()
    if passed and before.get("state") == "success":
        return
    own = repo.lower() == "romagroup/developmenthandbook"
    gh("-X", "POST", f"repos/{repo}/actions/workflows/{'gate' if own else 'review-gate'}.yml/dispatches", "-f", "ref=main")
    until = time.monotonic() + GATE_WAIT
    while time.monotonic() < until:
        time.sleep(POLL)
        if said().get("id") != before.get("id"):
            return
    print(f"note: the gate said nothing new in {GATE_WAIT} s")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--pr", required=True, type=int)
    ap.add_argument("--record", type=Path, help="the review's record: goes into AgentEvals first")
    ap.add_argument("--record-branch", help="your branch in AgentEvals (default: named like the PR's)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.record and a.dry_run:
        ap.error("--dry-run puts no record in: check it with review_record.py")
    if a.record:
        branch = a.record_branch or gh(f"repos/{a.repo}/pulls/{a.pr}")["head"]["ref"]
        if branch == "main":  # a fork's PR can come from a branch of that name
            raise SystemExit("the record needs a branch of its own: give --record-branch")
        number = put_record(a.record, a.repo, a.pr, branch)
        if number and land(review_gate.LEDGER, number):
            return 1
        passed = json.loads(a.record.read_text(encoding="utf-8"))["result"] == "pass"
        ask_gate(a.repo, a.pr, passed)
        if not passed:
            print(f"the record asks for changes, so {a.repo}#{a.pr} stays open")
            return 0
    return land(a.repo, a.pr, a.dry_run)


def land(repo: str, n: int, dry_run: bool = False) -> int:
    """Merges the PR if it may; 0 when it did."""
    until, updated = time.monotonic() + WAIT, set()
    while True:
        try:
            pr, why, behind, wait = look(repo, n)
        except subprocess.CalledProcessError:
            if not updated or time.monotonic() > until:
                raise
            time.sleep(POLL)  # one failed read doesn't end the wait
            continue
        head = pr["head"]["sha"]
        if not why or not wait or dry_run or time.monotonic() > until:
            break
        if behind and head not in updated:
            updated.add(head)
            print(f"{repo}#{n} is {behind} commit(s) behind: updating the branch, then waiting for its checks")
            try:
                gh("-X", "PUT", f"repos/{repo}/pulls/{n}/update-branch", "-f", f"expected_head_sha={head}")
            except subprocess.CalledProcessError as e:
                why.append(f"GitHub can't update the branch: {(e.stderr or '').strip()[:200]}")
                break
        time.sleep(POLL)
    if why:
        print(f"not merging {repo}#{n}:")
        for w in why:
            print(f"  - {w}")
        return 1
    if dry_run:
        print(f"{repo}#{n} may merge (dry run)")
        return 0
    gh("-X", "PUT", f"repos/{repo}/pulls/{n}/merge", "-f", "merge_method=squash", "-f", f"sha={head}")
    head_repo = ((pr["head"].get("repo") or {}).get("full_name") or "").lower()
    if head_repo == repo.lower():  # a fork's branch is not ours to delete
        try:
            gh("-X", "DELETE", f"repos/{repo}/git/refs/heads/{pr['head']['ref']}")
        except subprocess.CalledProcessError:
            pass  # already deleted by the repository setting, or not allowed here
    print(f"merged {repo}#{n} (squash) at {head[:12]}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as e:
        cmd = e.cmd if isinstance(e.cmd, str) else " ".join(map(str, e.cmd))
        sys.exit(f"{cmd[:200]}\nsaid: {(e.stderr or e.stdout or '').strip()[-1000:] or f'exit {e.returncode}'}")
