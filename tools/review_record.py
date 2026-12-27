"""Writes a review record and checks what it claims against GitHub.
See standards/review-before-merge.md.

    python3 tools/review_record.py new --repo ROMAGroup/X --pr 12 [--same-session]
    python3 tools/review_record.py run --file <record.json> [--why TEXT] -- cargo test
    python3 tools/review_record.py sabotage --file <record.json> --plan <breaks.json> [--jobs N] -- cargo test -p x
    python3 tools/review_record.py check <record.json>...
    python3 tools/review_record.py delta --repo ROMAGroup/X --pr 12   # in a checkout of X
    python3 tools/review_record.py check --added origin/main   # AgentEvals' CI

`new` writes the file with what GitHub knows about the PR's head: its CI runs,
how they ended and how many tests passed. `run` runs a command and adds what
came of it, so nobody types a result by hand. What is left to write is the
verdict, the notes and the findings.

`sabotage` breaks the change in every way the plan lists, one at a time, runs
the command on each, and writes which test caught it, or that none did, into the
evidence and the notes. The plan is a list of {"what": in your words, "file",
"old": text that is there once, "new"}, and "run" where one break has a command
of its own. It works on copies of the head, never in your checkout. A break that
doesn't build, or a command that doesn't pass on the unbroken head, proves
nothing, and it says so. With `--jobs` the unbroken head has to pass in all copies at once.
After each break its copy is put back, ignored files too, and on Linux all that
the command started is ended, also what outlives it. A break counts as caught
when the same test fails twice, the second time after all others had their first
turn: one that fails once can fail for another break's sake, or by chance.

`delta` is what a later round reads: everything the head has that the reviewed
commit and `main` together don't explain, a conflict's resolution included.
With nothing left, the pass still holds and no round is needed.

`check` refuses a record that says something GitHub or the code contradicts:
- the head is a commit of that PR,
- every cited CI run exists, ended as stated, ran on that head (or says `why`
  another commit's run counts), and its tests passed and failed as counted,
- every place named, in a finding, a ref or the notes, exists at that head,
  and the text quoted from it is there (SourceControl's code is never quoted),
- nothing in it looks like a key or is a machine's own path: records are public,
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
Until EVIDENCE_FROM a record may lack it. Uses `gh api`; standard library only.
"""

import argparse
import base64
import contextlib
import datetime as dt
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import threading
import time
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
# A number of tests said to have passed, however it is worded: "12 tests pass",
# "Ran 12 tests, OK", "All 12 unit tests are green", "passed 12 tests", "12 passed".
# "7 of 12 pass" is about something else.
N = r"(?<![\d,.#])(\d{1,3}(?:,\d{3})+|\d+)"
WELL = r"(?:OK|green|pass|passed|passes|succeeded|0 failed)\b"
COUNT = re.compile(
    rf"{N} (?:[\w'-]+ ){{0,3}}tests\b(?=(?:(?!\.\s|[;\n]| [1-9]).){{0,30}}\b{WELL})"
    rf"|\b(?:ran|passed|all|passes)[: ]+(?:all )?{N} (?:[\w'-]+ ){{0,3}}tests\b"
    rf"|(?<!of ){N} (?:pass|passed)\b", re.I)
# What must not get into a public repo. A line that shows one of these keys is
# cut, and `check` refuses a record that holds one.
SECRET = re.compile(
    r"\bgh[pousr]_\w{20,}|\bgithub_pat_\w{20,}|\bsk-[\w-]{20,}|\bxox[abeoprs]-[\w-]{10,}|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
    r"|\bAIza[\w-]{35}|\beyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]+|\bsc-[a-z]+-key-v\d+:\S+|-----BEGIN [A-Z ]*PRIVATE KEY(?s:.*?-----END|.*)"
    r"|(?i:\b(?:authorization|bearer|password|passwd|secret|token|api[_-]?key)\b\"?\s*[:=]\s*\"?(?:bearer |basic )?[\w+/.=-]{12,})")
HOME = re.compile(r"(?:/home/|/Users/|[A-Za-z]:\\+Users\\+)[\w.-]+|/root(?=/)")
CLOSED = {"romagroup/sourcecontrol"}  # its code may not be quoted in another repo

# What test programs say: cargo; unittest; flutter; vitest and jest; go test -json says none.
CARGO = re.compile(r"test result: \w+\. (\d+) passed; (\d+) failed")
UNITTEST = re.compile(r"^(?:\S+Z )?Ran (\d+) tests? in .*?^(?:\S+Z )?(OK|FAILED)(?: \((.*?)\))?", re.M | re.S)
FLUTTER = re.compile(r"(\d+) tests? passed(?:, (\d+) failed)?")
VITEST = re.compile(r"^(?:\S+Z )?\s*Tests\s+(?:(\d+) failed \| )?(\d+) passed", re.M)
# How they name a test that failed.
FAILED = (re.compile(r"^(?:\S+Z )?test (?:\S+ )?(\S+)(?: - should panic)? \.\.\. FAILED", re.M),
          re.compile(r"^(?:\S+Z )?(?:FAIL|ERROR): (\w+) \(.*?\)", re.M),
          re.compile(r"^(?:\S+Z )?\s*(?:FAIL|×)\s+(\S.*? > .*?)(?: \d+ms)?$", re.M),
          re.compile(r"^(?:\S+Z )?\d+:\d+ \+\d+(?: ~\d+)? -\d+: (.+) \[E\]$", re.M))
NOT_IMPORTED = re.compile(r"^(?:\S+Z )?ERROR: \S+ \(unittest\.loader\._FailedTest\b.*$", re.M)
RERUN = re.compile(r"^(?:\S+Z )?error: test failed, to rerun pass `(.*)`$", re.M)
RUNNING = re.compile(r"^(?:\S+Z )?\s*(?:Running(?: unittests)?|Doc-tests) (\S+)", re.M)
STAMP = re.compile(r"^\S+Z ")
CARGO_LIST = re.compile(r"^failures:\n((?:    \S+\n)+)\ntest result: FAILED", re.M)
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


def for_everyone(text):
    """`text` without this machine's folders and without anything that looks
    like a key. Also what the environment holds under such a name."""
    for name, value in os.environ.items():
        if len(value) >= 8 and re.search(r"TOKEN|SECRET|PASSW|KEY|CREDENTIAL", name, re.I):
            text = text.replace(value, "<cut>")
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
    for folder, short in ((top, "."), (os.getcwd(), "."), (tempfile.gettempdir(), "<tmp>"), (str(Path.home()), "~")):
        if len(folder) > 1:
            text = text.replace(folder, short)
    return HOME.sub("~", SECRET.sub("<cut>", text))


def what_it_said(raw):
    """The tests a command's output counts, what of it is kept, and all of it."""
    # Keys go before anything is shortened: half a key is no longer recognised.
    text = ANSI.sub("", raw.decode("utf-8", "replace")).replace("\r", "\n")
    n, text = counts(text), for_everyone(text)
    # What the counts come from is kept, however much is said after it.
    if n:
        kept = "\n".join(m[0] for r in (CARGO, UNITTEST, VITEST, FLUTTER) for m in r.finditer(text))
        kept = kept if counts(kept) == n and len(kept) <= SAID else f"test result: ok. {n[0]} passed; {n[1]} failed (added up)"
    else:
        kept = "\n".join(ln for ln in text.splitlines() if ln.strip())[-SAID:]
    return n, kept, text


def failing(text):
    """The names of the tests that failed, as their programs say them."""
    # Cargo lists them at the end. Before that comes what the tests said, which
    # for a test of a test runner is full of others' names.
    names = [n for m in CARGO_LIST.finditer(text) for n in m[1].split()]
    names = names or [m[1] for r in FAILED for m in r.finditer(text)]
    return list(dict.fromkeys(names))


def exactly(text):
    """The same to compare, with what else tells one test from another of the
    same name: its class, its file or its test program. A module that can't be
    imported is no test."""
    text = NOT_IMPORTED.sub("", text)
    lists, found, begin = list(CARGO_LIST.finditer(text)), set(), 0
    for i, m in enumerate(lists):
        end = lists[i + 1].start() if i + 1 < len(lists) else len(text)
        # Cargo names the program after what it said, and before it unless told to be quiet.
        where = RERUN.search(text, m.end(), end) or next(iter(list(RUNNING.finditer(text, begin, m.start()))[-1:]), None)
        found |= {f"{n} ({where[1] if where else ''})" for n in m[1].split()}
        begin = m.end()
    if lists:
        return found
    return {STAMP.sub("", m[0 if r in FAILED[:2] else 1]) for r in FAILED for m in r.finditer(text)}


# Runs a command and, when it is over or this gets a SIGTERM, ends all that it
# started, also what made a session of its own or outlived its parent: on Linux
# such a program comes to this one instead of to init. The command has a session
# of its own, so that `kill 0` in it doesn't reach this one. If something can't
# be ended this ends itself by a signal, which it does for nothing else.
KEEPER = r"""
import ctypes, os, signal, subprocess, sys, time
linux = sys.platform == "linux"
if linux and ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0):  # PR_SET_CHILD_SUBREAPER
    sys.exit("can't keep hold of what the command starts")
p, over = None, []
def stop(*_):
    over.append(1)
    if p:  # not `p.kill`, which can take the end of it away from below
        os.kill(p.pid, signal.SIGKILL)
signal.signal(signal.SIGTERM, stop)
p = subprocess.Popen(sys.argv[1:], start_new_session=linux)
if over:
    os.kill(p.pid, signal.SIGKILL)
def below():
    of = {}
    for d in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{d}/stat", "rb") as f:
                of.setdefault(int(f.read().rpartition(b")")[2].split()[1]), []).append(int(d))
        except OSError:
            pass
    found = [os.getpid()]
    for one in found:
        found += of.get(one, [])
    return found[1:]
if not linux:
    sys.exit(p.wait() % 256)
# Whoever comes here is let go when it has ended, as init does.
while (one := os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOWAIT).si_pid) != p.pid:
    os.waitpid(one, 0)
# From here on a second stop would only interrupt the rest.
signal.signal(signal.SIGTERM, signal.SIG_IGN)
code = p.wait()
until = time.monotonic() + 20
while True:
    if time.monotonic() > until:
        os.kill(os.getpid(), signal.SIGKILL)
    for one in below():
        try:
            os.kill(one, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    try:
        while os.waitpid(-1, os.WNOHANG)[0]:
            pass
    except ChildProcessError:
        break  # none is left: the list alone can miss one that forks as it is made
    time.sleep(0.002)
sys.exit(code if code >= 0 else 128 - code)
"""


def named(names):
    names = list(names)
    return ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "") or "a test"


def verdict(exit_code, tests, text):
    """How a break went: caught (with the tests that did), missed or void."""
    # A pipe can end well with a failed test in it, or with none that ran.
    if exit_code == 0 and tests and tests[0] and not tests[1]:
        return "missed", "no test"
    names = failing(text)
    # A module that unittest can't import counts as a test that failed.
    if not tests or not tests[1] or (NOT_IMPORTED.search(text) and not failing(NOT_IMPORTED.sub("", text))):
        return "void", "it broke the build or the run, so no test judged it"
    return "caught", named(names)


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
        n = int(next(g for g in m.groups() if g).replace(",", ""))
        if n not in known:
            errs.append(f"notes: \"{m[0]}\", but no run or command in the evidence counted {n} "
                        "(one from an earlier commit goes in with `why`)")
    ids = {r["id"] for r in e["runs"]}
    errs += [f"notes: run {n} is not in the evidence" for n in dict.fromkeys(RUN_ID.findall(rec["notes"]))
             if int(n) not in ids]
    return errs


def not_for_everyone(rec):
    """What a public repo must not get. Never says the key itself."""
    def texts(x):
        if isinstance(x, (dict, list)):
            for y in (*x, *x.values()) if isinstance(x, dict) else x:
                yield from texts(y)
        elif isinstance(x, str):
            yield x
    text = "\n".join(texts(rec))
    errs = ["it holds something that looks like a key or a password: take it out, and have it revoked if it is real"] \
        if SECRET.search(text) else []
    m = HOME.search(text)
    return errs + ([f"it holds a machine's own path ({m[0]})"] if m else [])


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
    more = []
    for left in (2, 1, 0):
        r = subprocess.run(["gh", "api", *more, path], capture_output=True)
        if r.returncode == 0:
            return r.stdout.decode("utf-8", "replace") if raw else json.loads(r.stdout)
        said = r.stderr.decode("utf-8", "replace")
        if re.search(r"HTTP (404|422)", said):
            return None
        # A newer `gh`, as CI has, wants to hear that colours in a log are
        # fine. Nothing here shows them, and `counts` takes them out.
        if raw and "--allow-escape-sequences" in said:
            more = ["--allow-escape-sequences"]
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
        if "gate" in (real.get("name") or ""):
            errs.append(f"run {r['id']} is the review gate's: it says nothing about the code")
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
            closed = repo.lower() in CLOSED
            if closed and x["says"].strip():
                errs.append(f"{kind}[{i}]: {repo}'s code isn't open: name the place and leave `says` empty")
            why = place_wrong(x["at"], None if closed else x["says"], read)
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
        old = not needed and max(now(), rec["reviewed_at"]) < EVIDENCE_FROM
        return [] if old else ["no `evidence`: start the record with tools/review_record.py new"]
    return shape(rec["evidence"]) or not_for_everyone(rec) + by_itself(rec) + against_github(rec)


# ---------- commands ----------

def file_name(rec):
    own = "-same-session" if rec.get("review_kind") == review_gate.SAME_SESSION else ""
    return f"{review_gate.prefix(rec['repo'], rec['pr'])}{rec['head_sha'][:12]}{own}.json"


def save(path, rec):
    text = json.dumps(rec, indent=1, ensure_ascii=False)
    # Counts on one line: agents read these files, and pay for each line.
    text = re.sub(r"\[\n\s+(\d+),\n\s+(\d+)\n\s+\]", r"[\1, \2]", text)
    path.parent.mkdir(parents=True, exist_ok=True)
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
    n, kept, _ = what_it_said(said)
    rec = json.loads(path.read_text(encoding="utf-8"))
    done = {"run": for_everyone(shlex.join(command)), "head_sha": head, "exit": p.returncode, "tests": n,
            "said": kept}
    done |= ({"changed": changed[:20]} if changed else {}) | ({"why": a.why} if a.why else {})
    rec["evidence"]["commands"].append(done)
    save(path, rec)
    print(f"\nadded to {path.name}, which becomes public:\n{json.dumps(done, indent=1, ensure_ascii=False)}")
    return done["exit"]


def broken_copy(at, one):
    """Puts one break in the copy at `at`. Gives the file and what it held."""
    path = (at / one["file"]).resolve()
    if at.resolve() not in path.parents or not path.is_file():
        raise SystemExit(f"{one['what']}: no file {one['file']} in the head")
    was = path.read_bytes()
    n = was.count(one["old"].encode())
    if n != 1 or one["old"] == one["new"]:
        raise SystemExit(f"{one['what']}: `old` is {n} times in {one['file']}, and has to be there once and differ from `new`")
    return path, was


def sabotage(a):
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    for one in plan:
        if not isinstance(one, dict) or not all(isinstance(one.get(k), str) for k in ("what", "file", "old", "new")):
            raise SystemExit("the plan is a list of objects with what, file, old and new")
        if not one["what"].strip():
            raise SystemExit("a break needs a `what`")
    if not plan or not command:
        raise SystemExit("no breaks in the plan, or no command after --")
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    inside = subprocess.run(["git", "rev-parse", "--show-prefix"], capture_output=True, text=True, check=True).stdout.strip()

    running, stopped, lock = set(), [], threading.Lock()

    def end(p):
        """`KEEPER` then ends what the command started. Not on Linux, that is
        only what stayed in its process group."""
        with contextlib.suppress(ProcessLookupError, PermissionError):
            p.terminate() if sys.platform == "linux" else os.killpg(p.pid, signal.SIGKILL)

    def stop(number, _):
        """Nothing is broken off: what runs is ended, and the rest stops by
        itself, so that the copies are made whole and taken away whole."""
        stopped.append(signal.Signals(number).name)
        for p in list(running):
            end(p)

    def still():
        if stopped:
            raise SystemExit(f"stopped by {stopped[0]}: nothing was added to the record")

    def git(*args, cwd=None, check=True):
        # Ctrl-C reaches what shares the terminal's session, and for a moment
        # git still does: ended then, it is asked again.
        for _ in range(20):
            done = subprocess.run(["git", *args], cwd=cwd, stdout=subprocess.DEVNULL, start_new_session=True)
            if done.returncode >= 0 or not stopped:
                break
        if check:
            done.check_returncode()

    def go(copy, cmd):
        at, env = copy
        began = time.monotonic()
        with tempfile.TemporaryFile() as out:
            p = subprocess.Popen([sys.executable, "-I", "-c", KEEPER, *cmd], cwd=at / inside,
                                 env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                 start_new_session=True)
            running.add(p)
            if stopped:  # before `stop` could see this one
                end(p)
            late = False
            try:
                p.wait(a.limit)
            except subprocess.TimeoutExpired:
                late = True
            end(p)
            p.wait()
            running.discard(p)
            if p.returncode < 0 and sys.platform == "linux" and not stopped:
                raise SystemExit(f"{shlex.join(cmd)}: something it started can't be ended, so what comes next proves nothing")
            out.seek(0)
            raw = out.read()
        # The next one finds the copy as the head has it, without what this left.
        git("reset", "-q", "--hard", head, cwd=at)
        git("clean", "-qffdx", cwd=at)
        return "late" if late else p.returncode, *what_it_said(raw), time.monotonic() - began

    def entry(what, cmd, code, n, kept):
        name = f"{what}: {shlex.join(cmd)}" if what else shlex.join(cmd)
        return {"run": for_everyone(name), "head_sha": head, "exit": code, "tests": n, "said": kept}

    def its(one):
        return shlex.split(one["run"]) if one.get("run") else command

    jobs = max(1, min(a.jobs, len(plan)))
    commands = [list(c) for c in dict.fromkeys(tuple(its(one)) for one in plan)]
    done, copies = [None] * len(plan), []
    before = {n: signal.getsignal(n) for n in (signal.SIGINT, signal.SIGTERM)}
    for n in before:
        signal.signal(n, stop)
    try:
        with tempfile.TemporaryDirectory(prefix="sabotage-", ignore_cleanup_errors=True) as tmp:
            try:
                # A build folder for each: two builds in one wait for each other, and
                # in the reviewer's own the broken program would stay behind.
                built = Path(os.environ.get("CARGO_TARGET_DIR") or Path(tmp) / "target")
                for i in range(jobs):
                    at = Path(tmp) / str(i)
                    # Python would take a break of the same length for the file it knows.
                    env = dict(os.environ, CARGO_TARGET_DIR=str(built.absolute() / f"sabotage-{i}"),
                               PYTHONDONTWRITEBYTECODE="1")
                    copies.append((at, env))
                    git("worktree", "add", "-q", "--detach", str(at), head)
                for one in plan:
                    broken_copy(copies[0][0], one)  # all of them can be made, before the first runs
                whole = []
                with ThreadPoolExecutor(jobs) as pool:
                    for cmd in commands:
                        # In every copy at once, as the breaks will: tests that get in each
                        # other's way, over a port or a file, show it here.
                        for code, n, kept, _, secs in pool.map(lambda c, cmd=cmd: go(c, cmd), copies):
                            still()
                            print(f"unbroken: {shlex.join(cmd)}: exit {code}, {n} ({secs:.0f} s)", flush=True)
                            if code != 0 or not n or not n[0] or n[1]:
                                raise SystemExit("it doesn't pass on the unbroken head"
                                                 + (f" {jobs} times at once" if jobs > 1 else "")
                                                 + f", so breaks prove nothing:\n{kept}")
                        whole.append(entry("", cmd, code, n, kept))
                    todo = iter(enumerate(plan))

                    def tried(copy, one, again=""):
                        path, was = broken_copy(copy[0], one)
                        path.write_bytes(was.replace(one["old"].encode(), one["new"].encode()))
                        code, n, kept, text, secs = go(copy, its(one))
                        # A test that hangs where it passed before has noticed.
                        how, by = ("caught", f"no end after {a.limit} s") if code == "late" else verdict(code, n, text)
                        names = {by} if code == "late" else exactly(text)
                        code = 124 if code == "late" else code
                        said = entry(f"with the break \"{one['what']}\"{again}", its(one), code, n, kept)
                        return how, by, names, said | {"changed": [one["file"]]}, secs

                    def work(copy):
                        while not stopped:
                            with lock:
                                i, one = next(todo, (None, None))
                            if one is None:
                                return
                            how, by, names, said, secs = tried(copy, one, ", again" if done[i] else "")
                            if stopped:
                                return  # what a test says when it is ended is no finding
                            if done[i]:  # caught once: by the same test again?
                                _, first, at_first, entries = done[i]
                                both = names & at_first
                                if how == "caught" and (both or not names | at_first):
                                    by = first if both == at_first else named(sorted(both))
                                else:
                                    how, by = "unsure", f"{first} failed once and not again"
                                done[i] = (how, by, names, entries + [said])
                            else:
                                done[i] = (how, by, names, [said])
                                how = "caught once" if how == "caught" else how
                            print(f"{how}: {one['what']} -> {by} ({secs:.0f} s)", flush=True)
                    list(pool.map(work, copies))
                    # A test can fail for something else: another run beside it,
                    # or chance. So each break is tried twice, with others beside it.
                    todo = iter([(i, plan[i]) for i, d in reversed(list(enumerate(done))) if d and d[0] == "caught"])
                    list(pool.map(work, copies))
            finally:
                for at, _ in copies:
                    git("worktree", "remove", "--force", "--force", str(at), check=False)
    finally:
        for n, was in before.items():
            if not stopped:
                signal.signal(n, was)
    still()
    path = Path(a.file)
    rec = json.loads(path.read_text(encoding="utf-8"))
    rec["evidence"]["commands"] += whole + [e for d in done for e in d[3]]
    lines = [f"- {one['what']} -> {by}" + (" (NOT CAUGHT)" if how in ("missed", "unsure") else "") for one, (how, by, *_) in zip(plan, done)]
    rec["notes"] = for_everyone(rec["notes"].rstrip() + "\n\nSabotage, by `review_record.py sabotage`:\n" + "\n".join(lines)).lstrip()
    save(path, rec)
    bad = [one["what"] for one, (how, *_) in zip(plan, done) if how != "caught"]
    print(f"\n{len(plan) - len(bad)} of {len(plan)} breaks caught; added to {path.name}, which becomes public")
    return 1 if bad else 0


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
    b = sub.add_parser("sabotage")
    b.add_argument("--file", required=True)
    b.add_argument("--plan", required=True, help="a JSON list of breaks: what, file, old, new")
    b.add_argument("--jobs", type=int, default=1, help="breaks tried at the same time, each with a build of its own")
    b.add_argument("--limit", type=int, default=900, help="seconds for one run, its build too")
    b.add_argument("command", nargs=argparse.REMAINDER)
    c = sub.add_parser("check")
    c.add_argument("files", nargs="*")
    c.add_argument("--added", metavar="REF", help="also every record added since this commit")
    d = sub.add_parser("delta")
    d.add_argument("--repo", required=True)
    d.add_argument("--pr", required=True, type=int)
    d.add_argument("--since", help="the commit reviewed (default: the newest record's)")
    d.add_argument("--git", default=".", help="a checkout of the repo")
    a = ap.parse_args(argv)
    return {"new": new, "run": run, "sabotage": sabotage, "check": check, "delta": delta}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
