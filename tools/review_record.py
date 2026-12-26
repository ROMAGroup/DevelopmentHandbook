"""Writes a review record and checks what it claims against GitHub.
See standards/review-before-merge.md.

    python3 tools/review_record.py new --repo ROMAGroup/X --pr 12 [--same-session]
    python3 tools/review_record.py run --file <record.json> [--why TEXT] -- cargo test
    python3 tools/review_record.py check <record.json>...
    python3 tools/review_record.py delta --repo ROMAGroup/X --pr 12   # in a checkout of X
    python3 tools/review_record.py check --added origin/main   # AgentEvals' CI

`new` writes the file with what GitHub knows about the PR's head: its CI runs,
how they ended and how many tests passed. `run` runs a command and adds what
came of it, so nobody types a result by hand. What is left to write is the
verdict, the notes and the findings.

`delta` is what a later round reads: everything the head has that the reviewed
commit and `main` together don't explain, a conflict's resolution included.
With nothing left, the pass still holds and no round is needed.

`check` refuses a record that says something GitHub or the code contradicts:
- the head is a commit of that PR,
- every cited CI run exists, ended as stated, ran on that head (or says `why`
  another commit's run counts), and its tests passed and failed as counted,
- every place named, in a finding, a ref or the notes, exists at that head,
  and the text quoted from it is there,
- every finding names what shows it: a command or a run that is in the record,
- a pass has something that ran on the head and no finding that blocks, and a
  refusal has one that does,
- a run number or a count of passed tests in the notes is in the evidence too,
- what wasn't checked is listed, or the list is empty on purpose.
It can't see whether a command in `commands` really ran: `run` writes those.

Evidence in a record (all five lists, any may be empty):
  runs         {id, conclusion, head_sha, tests: {job: [passed, failed]}, why?, repo?}
  commands     {run, head_sha, exit, tests: [passed, failed] | null, said, changed?, why?}
  refs         {at: "path:line", says: "text on that line"}
  findings     {blocks, what, at, says, shown_by: a command's `run` or a run's id}
  not_checked  ["macOS (paused)", ...]
Records from before EVIDENCE_FROM need none. Uses `gh api`; standard library only.
"""

import argparse
import base64
import datetime as dt
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))

import review_gate  # noqa: E402

EVIDENCE_FROM = "2026-12-28T00:00:00Z"
SAID = 600  # characters kept of what a command said last
NEAR = 3  # lines a quoted text may be away from the line named
SHAPE = {
    "runs": ({"id": int, "conclusion": str, "head_sha": str, "tests": dict}, {"why": str, "repo": str}),
    "commands": ({"run": str, "head_sha": str, "exit": int, "tests": (list, type(None)), "said": str},
                 {"changed": list, "why": str}),
    "refs": ({"at": str, "says": str}, {}),
    "findings": ({"blocks": bool, "what": str, "at": str, "says": str, "shown_by": (str, int)}, {}),
}
PLACE = re.compile(r"(?<![\w/.@-])((?:[\w.-]+/)+[\w.-]+\.[A-Za-z]{1,5}|[\w-]+\.(?:rs|py|tsx?|dart|sh|md|ya?ml|toml|go|m?js|css|sql|lean))"
                   r":(\d+)\b")
RUN_ID = re.compile(r"(?<![\w.])(\d{11})(?![\w.]\w)")
COUNT = re.compile(r"(?<![\d,.])(\d{1,3}(?:,\d{3})+|\d+) "
                   r"(?:(?:[\w-]+ ){0,2}tests? (?:pass|passed|passes|OK|green)|pass|passed)\b")
# What test programs say: cargo; unittest; flutter; vitest and jest; go test -json says none.
CARGO = re.compile(r"test result: \w+\. (\d+) passed; (\d+) failed")
UNITTEST = re.compile(r"^(?:\S+Z )?Ran (\d+) tests? in .*?^(?:\S+Z )?(OK|FAILED)(?: \((.*?)\))?", re.M | re.S)
FLUTTER = re.compile(r"(\d+) tests? passed(?:, (\d+) failed)?")
VITEST = re.compile(r"^(?:\S+Z )?\s*Tests\s+(?:(\d+) failed \| )?(\d+) passed", re.M)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


# ---------- pure (tested) ----------

def counts(text):
    """[passed, failed] over every test program in the text; None when none
    of them said how many."""
    text = ANSI.sub("", text)
    found = [(int(p), int(f)) for p, f in CARGO.findall(text)]
    for ran, _, more in UNITTEST.findall(text):
        said = dict(re.findall(r"(\w+)=(\d+)", more))
        bad = int(said.get("failures", 0)) + int(said.get("errors", 0))
        found.append((int(ran) - bad - int(said.get("skipped", 0)), bad))
    found += [(int(p), int(f or 0)) for f, p in VITEST.findall(text)]
    found += [(int(p), int(f or 0)) for p, f in FLUTTER.findall(text)]
    return [sum(p for p, _ in found), sum(f for _, f in found)] if found else None


def shape(evidence):
    """What is wrong with the form of `evidence`."""
    if not isinstance(evidence, dict):
        return ["`evidence` is not an object"]
    errs = [f"evidence: unknown field `{k}`" for k in evidence if k not in SHAPE and k != "not_checked"]
    for k, (needs, may) in SHAPE.items():
        if not isinstance(evidence.get(k), list):
            errs.append(f"evidence: `{k}` missing or not a list")
            continue
        for i, x in enumerate(evidence[k]):
            if not isinstance(x, dict):
                errs.append(f"{k}[{i}]: not an object")
                continue
            for f, t in needs.items():
                if not isinstance(x.get(f), t) or (t is int and isinstance(x[f], bool)):
                    errs.append(f"{k}[{i}]: `{f}` missing or of the wrong kind")
            errs += [f"{k}[{i}]: `{f}` is of the wrong kind" for f, t in may.items() if f in x and not isinstance(x[f], t)]
            errs += [f"{k}[{i}]: unknown field `{f}`" for f in x if f not in needs and f not in may]
    left = evidence.get("not_checked")
    if not isinstance(left, list) or not all(isinstance(x, str) and x.strip() for x in left):
        errs.append("evidence: `not_checked` missing or not a list of texts: say what you didn't check")
    return errs


def told(evidence):
    """Every number of passed tests that the evidence holds: per job, per run, per command."""
    out = set()
    for r in evidence["runs"]:
        passed = [t[0] for t in r["tests"].values()]
        out |= {*passed, sum(passed)}
    return out | {c["tests"][0] for c in evidence["commands"] if c["tests"]}


def by_itself(rec):
    """What a record with well-formed evidence contradicts in itself."""
    e, errs, head = rec["evidence"], [], rec["head_sha"]
    shown = {c["run"] for c in e["commands"]} | {str(r["id"]) for r in e["runs"]}
    for i, f in enumerate(e["findings"]):
        if str(f["shown_by"]) not in shown:
            errs.append(f"findings[{i}]: `shown_by` is no command or run of this record: a finding needs "
                        "something that ran and shows it, and a suspicion goes in the notes as a question")
        if not f["what"].strip():
            errs.append(f"findings[{i}]: `what` is empty")
    blocks = [f for f in e["findings"] if f["blocks"]]
    if rec["result"] == "pass" and blocks:
        errs.append(f"a pass with a finding that blocks: {blocks[0]['what'][:80]}")
    if rec["result"] != "pass" and not blocks:
        errs.append("changes requested with no finding that blocks: pass it, and list the findings")
    if rec["result"] == "pass" and not any(
            r["head_sha"] == head and r["conclusion"] == "success" for r in e["runs"]) and not any(
            c["head_sha"] == head and c["exit"] == 0 and not c.get("changed") for c in e["commands"]):
        errs.append("a pass, but nothing in the evidence ran on the head and succeeded")
    for i, c in enumerate(e["commands"]):
        if c["head_sha"] != head and not c.get("why", "").strip():
            errs.append(f"commands[{i}]: ran on {c['head_sha'][:9]}, not on the head: say `why` it counts")
        if c["tests"] != counts(c["said"]):
            errs.append(f"commands[{i}]: says {c['tests']} tests, but `said` shows {counts(c['said'])}")
    known = told(e)
    for m in COUNT.finditer(rec["notes"]):
        n = int(m[1].replace(",", ""))
        if n not in known:
            errs.append(f"notes: \"{m[0]}\", but no run or command in the evidence counted {n}")
    ids = {r["id"] for r in e["runs"]}
    errs += [f"notes: run {n} is not in the evidence" for n in dict.fromkeys(RUN_ID.findall(rec["notes"]))
             if int(n) not in ids]
    return errs


def place_wrong(at, says, read):
    """Why `at` ("path:line") doesn't hold the text `says`; None when it does.
    read(path) gives the file's text at the head, or None."""
    m = re.fullmatch(r"(.+):(\d+)", at)
    if not m:
        return f"{at!r} is not a path and a line, like src/a.rs:12"
    text = read(m[1])
    if text is None:
        return f"{m[1]} doesn't exist at the head"
    lines, n = text.splitlines(), int(m[2])
    if not 1 <= n <= len(lines):
        return f"{m[1]} has {len(lines)} lines, not {n}"
    if says is None:
        return None
    if not says.strip():
        return f"{at}: `says` is empty: quote the line"
    if not any(says.strip() in line for line in lines[max(0, n - 1 - NEAR):n + NEAR]):
        return f"{at} doesn't say {says.strip()[:80]!r}"
    return None


# ---------- GitHub ----------

class Unreadable(Exception):
    """GitHub gave no answer, which proves nothing about the record."""


def gh(path, raw=False):
    """What GitHub answers; None when it says there is no such thing."""
    for left in (2, 1, 0):
        r = subprocess.run(["gh", "api", path], capture_output=True)
        if r.returncode == 0:
            return r.stdout.decode("utf-8", "replace") if raw else json.loads(r.stdout)
        said = r.stderr.decode("utf-8", "replace")
        if re.search(r"HTTP (404|422)", said):
            return None
        if not left:
            raise Unreadable(f"{path}: {said.strip()[:200]}")


def listed(path, key=None):
    out, page = [], 1
    while True:
        got = gh(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}") or []
        got = got[key] if key and got else got
        out += got
        if len(got) < 100:
            return out
        page += 1


def tests_of(repo, run):
    """{job: [passed, failed]} of a run, from its logs."""
    jobs = [j for j in listed(f"repos/{repo}/actions/runs/{run}/jobs", "jobs")
            if j.get("conclusion") not in (None, "skipped")]

    def one(j):
        return j["name"], counts(gh(f"repos/{repo}/actions/jobs/{j['id']}/logs", raw=True) or "")
    with ThreadPoolExecutor(8) as pool:
        return {n: c for n, c in pool.map(one, jobs) if c and any(c)}


def reader(repo, head):
    """read(path): a file's text at `head`."""
    seen = {}

    def read(path):
        if path not in seen:
            f = gh(f"repos/{repo}/contents/{quote(path)}?ref={head}")
            if isinstance(f, dict) and f.get("type") == "file":
                if f.get("encoding") != "base64":  # over 1 MB
                    f = gh(f"repos/{repo}/git/blobs/{f['sha']}")
                seen[path] = base64.b64decode(f["content"]).decode("utf-8", "replace")
            else:
                seen[path] = None
        return seen[path]
    return read


def against_github(rec):
    """What GitHub contradicts in a record that is well formed."""
    repo, head, e, errs = rec["repo"], rec["head_sha"], rec["evidence"], []
    pr = gh(f"repos/{repo}/pulls/{rec['pr']}")
    if pr is None:
        return [f"{repo} has no pull request {rec['pr']}"]
    commits = {c["sha"] for c in listed(f"repos/{repo}/pulls/{rec['pr']}/commits")} | {pr["head"]["sha"]}
    if head not in commits:
        return [f"head_sha {head[:9]} is no commit of {repo}#{rec['pr']}"]
    for r in e["runs"]:
        where = r.get("repo", repo)
        real = gh(f"repos/{where}/actions/runs/{r['id']}")
        if real is None:
            errs.append(f"run {r['id']} doesn't exist in {where}")
            continue
        if real["conclusion"] != r["conclusion"]:
            errs.append(f"run {r['id']} ended {real['conclusion'] or real['status']}, not {r['conclusion']}")
        if real["head_sha"] != r["head_sha"]:
            errs.append(f"run {r['id']} ran on {real['head_sha'][:9]}, not on {r['head_sha'][:9]}")
        elif r["head_sha"] != head and not r.get("why", "").strip():
            errs.append(f"run {r['id']} ran on {r['head_sha'][:9]}, not on the head: say `why` it counts")
        if r["tests"]:
            really = tests_of(where, r["id"])
            errs += [f"run {r['id']}, {job}: its log says {really.get(job)}, not {said} tests passed and failed"
                     for job, said in r["tests"].items() if really.get(job) != said]
    read = reader(repo, head)
    for kind in ("refs", "findings"):
        for i, x in enumerate(e[kind]):
            why = place_wrong(x["at"], x["says"], read)
            errs += [f"{kind}[{i}]: {why}"] if why else []
    for path, line in dict.fromkeys(PLACE.findall(rec["notes"])):
        if "/" in path:  # a bare name can be in any folder
            why = place_wrong(f"{path}:{line}", None, read)
            errs += [f"notes: {why}"] if why else []
    return errs


def problems(rec, needed=True):
    """Every claim of one record that doesn't hold."""
    repo, pr = rec.get("repo"), rec.get("pr")
    errs = review_gate.valid_approval(rec, repo, pr) if isinstance(repo, str) and isinstance(pr, int) else ["no repo or pr"]
    if errs:
        return errs
    if "evidence" not in rec:
        old = not needed and rec["reviewed_at"] < EVIDENCE_FROM
        return [] if old else ["no `evidence`: start the record with tools/review_record.py new"]
    return shape(rec["evidence"]) or by_itself(rec) + against_github(rec)


# ---------- commands ----------

def file_name(rec):
    own = "-same-session" if rec.get("review_kind") == review_gate.SAME_SESSION else ""
    return f"{review_gate.prefix(rec['repo'], rec['pr'])}{rec['head_sha'][:12]}{own}.json"


def save(path, rec):
    text = json.dumps(rec, indent=1, ensure_ascii=False)
    # Counts on one line: agents read these files, and pay for each line.
    text = re.sub(r"\[\n\s+(\d+),\n\s+(\d+)\n\s+\]", r"[\1, \2]", text)
    path.write_text(text + "\n", encoding="utf-8")


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new(a):
    pr = gh(f"repos/{a.repo}/pulls/{a.pr}")
    if pr is None:
        raise SystemExit(f"{a.repo} has no pull request {a.pr}")
    head = pr["head"]["sha"]
    runs = [{"id": r["id"], "conclusion": r["conclusion"], "head_sha": head, "tests": tests_of(a.repo, r["id"])}
            for r in listed(f"repos/{a.repo}/actions/runs?head_sha={head}", "workflow_runs")
            if r["conclusion"] and "gate" not in r["name"]]
    rec = {"schema": review_gate.SCHEMA, "repo": a.repo, "pr": a.pr, "head_sha": head, "reviewer": a.reviewer,
           "reviewed_at": now(), "result": "", "notes": ""}
    if a.same_session:
        rec["review_kind"] = review_gate.SAME_SESSION
    rec["evidence"] = {"runs": runs, "commands": [], "refs": [], "findings": [], "not_checked": []}
    path = Path(a.dir) / file_name(rec)
    save(path, rec)
    print(f"{path}: {len(runs)} finished CI run(s) on {head[:9]}. Write `result`, `notes`, the findings and `not_checked`.")
    return 0


def run(a):
    path = Path(a.file)
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command:
        raise SystemExit("no command after --")

    def git(*args):
        return subprocess.run(["git", *args], capture_output=True, text=True).stdout
    changed = [ln[3:] for ln in git("status", "--porcelain").splitlines()]
    head = git("rev-parse", "HEAD").strip()
    said = bytearray()
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as p:
        for some in iter(lambda: p.stdout.read1(65536), b""):
            said += some
            sys.stdout.buffer.write(some)
            sys.stdout.flush()
    text = ANSI.sub("", said.decode("utf-8", "replace")).replace("\r", "\n")
    n = counts(text)
    # What the counts come from is kept, however much is said after it.
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if n:
        kept = "\n".join(m[0] for r in (CARGO, UNITTEST, VITEST, FLUTTER) for m in r.finditer(text))
        kept = kept if counts(kept) == n and len(kept) <= SAID else f"test result: ok. {n[0]} passed; {n[1]} failed (added up)"
    else:
        kept = "\n".join(lines)[-SAID:]
    rec = json.loads(path.read_text(encoding="utf-8"))
    done = {"run": " ".join(command), "head_sha": head, "exit": p.returncode, "tests": n, "said": kept}
    done |= ({"changed": changed[:20]} if changed else {}) | ({"why": a.why} if a.why else {})
    rec["evidence"]["commands"].append(done)
    save(path, rec)
    print(f"added to {path.name}: exit {done['exit']}, tests {n}")
    return done["exit"]


def check(a):
    files = [Path(f) for f in a.files]
    if a.added:
        out = subprocess.run(["git", "diff", "--name-only", "--diff-filter=A", "-z", f"{a.added}...HEAD", "--",
                              review_gate.APPROVALS], capture_output=True, text=True, check=True).stdout
        files += [Path(f) for f in out.split("\0") if f.endswith(".json")]
    bad = 0
    for f in files:
        try:
            rec = json.loads(f.read_text(encoding="utf-8"))
            errs = problems(rec, needed=not a.added) if isinstance(rec, dict) else ["not an object"]
        except ValueError as e:
            errs = [str(e)]
        except Unreadable as e:
            errs = [f"can't be checked now, try again: {e}"]
        bad += bool(errs)
        print(f"{'WRONG' if errs else 'ok'}  {f.name}")
        for e in errs:
            print(f"  - {e}")
    print(f"{len(files)} record(s), {bad} with claims that don't hold")
    return 1 if bad else 0


def beyond_main(gitdir, reviewed, head, base="refs/gate/base"):
    """The diff from `reviewed` with main merged in to `head`. Where the two
    conflict, git's own marked-up merge stands in, so the diff shows how the
    conflict was resolved."""
    def git(*args, ok=(0,)):
        r = review_gate.git(gitdir, *args)
        if r.returncode not in ok:
            raise SystemExit(f"git {args[0]}: {r.stderr.strip()[:300] or r.stdout.strip()[:300]}")
        return r.stdout
    if review_gate.git(gitdir, "merge-base", "--is-ancestor", reviewed, head).returncode != 0:
        raise SystemExit(f"{reviewed[:9]} is no ancestor of the head: history was rewritten, so read the whole change")
    bases = git("merge-base", "--all", head, base).split()
    if len(bases) != 1:
        raise SystemExit("main came in more than one way, so git can't tell what is new: read the whole change")
    tree = git("merge-tree", "--write-tree", "--no-messages", reviewed, bases[0], ok=(0, 1)).split("\n")[0]
    return git("diff", "--no-ext-diff", "--no-textconv", tree, head)


def delta(a):
    pr = gh(f"repos/{a.repo}/pulls/{a.pr}")
    head, since = pr["head"]["sha"], a.since
    if not since:
        review_gate.api = lambda path: gh(path.lstrip("/"))
        records = sorted(review_gate.approvals_for(a.repo, a.pr), key=lambda x: x["reviewed_at"])
        if not records:
            raise SystemExit("no record yet: read the whole change")
        since = records[-1]["head_sha"]
    if not review_gate.fetched(a.git, a.pr, pr["base"]["ref"], head):
        raise SystemExit(f"{a.git} is no checkout of {a.repo}, or the PR just moved")
    new_since = beyond_main(a.git, since, head)
    print(new_since or f"Nothing but main came in since {since[:9]}: its verdict still holds.")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    session = os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID", "").replace("cse_", "session_")
    n = sub.add_parser("new")
    n.add_argument("--repo", required=True)
    n.add_argument("--pr", required=True, type=int)
    n.add_argument("--reviewer", default=session, required=not session, help="your session id")
    n.add_argument("--same-session", action="store_true", help="your session wrote any of the PR")
    n.add_argument("--dir", default=".")
    r = sub.add_parser("run")
    r.add_argument("--file", required=True)
    r.add_argument("--why", help="why a run on another commit than the head counts")
    r.add_argument("command", nargs=argparse.REMAINDER)
    c = sub.add_parser("check")
    c.add_argument("files", nargs="*")
    c.add_argument("--added", metavar="REF", help="also every record added since this commit")
    d = sub.add_parser("delta")
    d.add_argument("--repo", required=True)
    d.add_argument("--pr", required=True, type=int)
    d.add_argument("--since", help="the commit reviewed (default: the newest record's)")
    d.add_argument("--git", default=".", help="a checkout of the repo")
    a = ap.parse_args(argv)
    return {"new": new, "run": run, "check": check, "delta": delta}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
