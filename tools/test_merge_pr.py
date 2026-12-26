import base64
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import merge_pr as m  # noqa: E402

OPEN = {"state": "open", "draft": False}
GREEN = [{"name": "check", "status": "completed", "conclusion": "success",
          "app": {"slug": "github-actions"}}]
GATE_OK = [{"context": "review-gate", "state": "success", "description": "small"}]


class Blockers(unittest.TestCase):
    def test_all_green_may_merge(self):
        self.assertEqual(m.blockers(OPEN, GREEN, GATE_OK, 0), [])

    def test_green_gate_job_with_pending_gate_status_is_refused(self):
        # What happened to SourceControl #32 and #33.
        checks = GREEN + [{"name": "gate / review-gate", "status": "completed", "conclusion": "success"}]
        statuses = [{"context": "review-gate", "state": "pending",
                     "description": "888 lines: waiting for review"}]
        why = m.blockers(OPEN, checks, statuses, 0)
        self.assertTrue(any("review-gate is pending" in w for w in why), why)

    def test_missing_gate_status_is_refused(self):
        self.assertTrue(m.blockers(OPEN, GREEN, [], 0))

    def test_failed_or_running_check_is_refused(self):
        for c in ({"name": "x", "status": "in_progress", "conclusion": None},
                  {"name": "x", "status": "completed", "conclusion": "failure"}):
            self.assertTrue(m.blockers(OPEN, GREEN + [c], GATE_OK, 0), c)
        # Every other end GitHub has that isn't a pass, and one it may add.
        for end in ("cancelled", "timed_out", "action_required", "stale", "startup_failure", None, "new"):
            c = {"name": "x", "status": "completed", "conclusion": end}
            self.assertEqual(m.blockers(OPEN, GREEN + [c], GATE_OK, 0), [f"check x ended {end}"])

    def test_a_cancelled_check_counts_for_nothing_when_its_twin_passed(self):
        # SourceControl #161: one push, two runs of ci, the first cancelled.
        ids = iter(range(1, 999))

        def check(end, suite, name="x", status="completed"):
            return {"id": next(ids), "name": name, "status": status, "conclusion": end, "check_suite": {"id": suite}}

        def run(suite, path="ci.yml", event="pull_request"):
            return {"check_suite_id": suite, "path": path, "event": event}
        runs = [run(1), run(2), run(3, path="platforms.yml"), run(4, event="push"), run(5, path=None), run(6, path=None)]
        gone, ok = check("cancelled", 1), check("success", 2)
        self.assertEqual([m.twins(c, runs) for c in ([gone, ok], [ok, gone])], [{gone["id"]}] * 2)
        # Another job, workflow or event; a suite no run has; no pass at all.
        for twin in (check("success", 2, name="y"), check("success", 3), check("success", 4), check("success", 5),
                     check("success", 99), check("skipped", 2), check("neutral", 2), check("cancelled", 2),
                     check("failure", 2), check(None, 2, status="in_progress"), {"id": 0, "name": "x", "conclusion": "success"}):
            self.assertEqual(m.twins([gone, twin], runs), set(), twin)
        for suite in (5, 99):  # nothing says what the cancelled one was
            self.assertEqual(m.twins([check("cancelled", suite), check("success", suite), check("success", 6)], runs), set())
        # Only a cancelled one: a failure stands, whatever else passed.
        for end in ("failure", "timed_out", "stale", None):
            self.assertEqual(m.twins([check(end, 1), ok], runs), set(), end)

    def test_only_the_cancelled_twin_is_left_out_of_what_a_merge_asks(self):
        def check(id, end, suite):
            return {"id": id, "name": "x", "status": "completed", "conclusion": end, "check_suite": {"id": suite}}
        answers = {"pulls/7": dict(OPEN, head={"sha": "h"}, base={"ref": "main"}, body=""), "compare": {"behind_by": 0},
                   "branches": {}, "statuses": GATE_OK,
                   "actions/runs?head_sha=h&": {"workflow_runs": [{"check_suite_id": n, "path": p, "event": "pull_request"}
                                                                  for n, p in ((1, "ci"), (2, "ci"), (3, "platforms"))]}}
        for passed_in, why in ((2, []), (3, ["check x ended cancelled"])):
            answers["check-runs"] = {"check_runs": GREEN + [check(1, "cancelled", 1), check(2, "success", passed_in)]}
            with mock.patch.object(m, "gh", lambda p: next(v for k, v in answers.items() if k in p)), \
                    mock.patch.object(m, "records_only", lambda *a: False), mock.patch.object(m, "unanswered", lambda *a: []), \
                    mock.patch.object(m, "gate_now", lambda *a: "success"):
                self.assertEqual(m.look("ROMAGroup/X", 7)[1], why)

    def test_another_status_that_is_not_green_is_refused(self):
        for state in ("pending", "failure", "error"):
            self.assertEqual(m.blockers(OPEN, GREEN, GATE_OK + [{"context": "ci/x", "state": state}], 0),
                             [f"status ci/x is {state}"])

    def test_a_head_none_of_the_repos_own_checks_passed_on_is_refused(self):
        # `[skip ci]` stops GitHub's workflows, not Apps; with no required
        # checks (Driftlight, JunkMaxxer) nothing else would notice.
        gate = {"name": "gate / review-gate", "status": "completed", "conclusion": "success",
                "app": {"slug": "github-actions"}}
        rivet = {"name": "Rivet: Change Passport", "status": "completed", "conclusion": "neutral",
                 "app": {"slug": "rivetga"}}
        skipped = dict(GREEN[0], conclusion="skipped")
        for checks in ([], [rivet], [gate], [gate, rivet], [gate, skipped],
                       [gate, dict(rivet, conclusion="success")]):
            self.assertEqual(m.blockers(OPEN, checks, GATE_OK, 0),
                             ["none of the repo's own checks has passed on the head"], checks)
        self.assertEqual(m.blockers(OPEN, GREEN + [gate, rivet], GATE_OK, 0), [])

    def test_behind_draft_or_closed_is_refused(self):
        self.assertTrue(m.blockers(OPEN, GREEN, GATE_OK, 2))
        self.assertTrue(m.blockers({"state": "open", "draft": True}, GREEN, GATE_OK, 0))
        self.assertTrue(m.blockers({"state": "closed"}, GREEN, GATE_OK, 0))

    def test_a_required_check_that_has_not_started_is_refused(self):
        why = m.blockers(OPEN, GREEN, GATE_OK, 0, ["server", "review-gate"])
        self.assertEqual(why, ["required check server has not started"])
        # Named by a check run or by a commit status, it counts.
        name = GREEN[0]["name"]
        self.assertEqual(m.blockers(OPEN, GREEN, GATE_OK, 0, [name, "review-gate"]), [])

    def test_only_the_newest_status_per_context_counts(self):
        raw = [
            {"context": "review-gate", "state": "pending", "updated_at": "2026-12-12T10:00:00Z"},
            {"context": "review-gate", "state": "success", "updated_at": "2026-12-12T11:00:00Z"},
        ]
        self.assertEqual([s["state"] for s in m.latest_statuses(raw)], ["success"])
        raw.reverse()
        self.assertEqual([s["state"] for s in m.latest_statuses(raw)], ["success"])

    def test_same_second_statuses_take_the_newest(self):
        # The API lists statuses newest first; two set in the same second
        # have equal timestamps, and the newer one (higher id) must win.
        raw = [
            {"id": 2, "context": "review-gate", "state": "pending", "updated_at": "2026-12-12T10:00:00Z"},
            {"id": 1, "context": "review-gate", "state": "success", "updated_at": "2026-12-12T10:00:00Z"},
        ]
        self.assertEqual([s["state"] for s in m.latest_statuses(raw)], ["pending"])
        self.assertTrue(m.blockers(OPEN, GREEN, m.latest_statuses(raw), 0))


# As Rivet's check run on SourceControl #100 had it, cut short.
SUMMARY = """**6 file(s) changed** (+18 / -5), **3 downstream consumer(s)**, **2 unknown(s)**.

### Required validation

- `crates/sc/src/audit.rs`: exercises changed code 1 import away (High confidence)

### Possible collisions with open changes

- #97 A branch's own rules file adds to main's \\(\\#44\\): \\#97 removes \\`Repo::rules\\_when\\` (High confidence)
- #9 Bring in GitHub: this change changes \\`AgentDeny\\` &amp; 23 more (Medium confidence)
- ...and 4 more

### Related open changes

- #55 Something else: same file\\(s\\): docs/governance.md

### What Rivet could not determine

- No test file imports these changed files within the followed depth: tools/check\\_it.py. Tests may still cover them.
"""


class Rivet(unittest.TestCase):
    def test_reads_collisions_and_untested_files(self):
        collisions, notes = m.rivet_says(SUMMARY)
        self.assertEqual(list(collisions), [97, 9])  # not #44 in a title, nor a related change
        self.assertIn("main's (#44): #97 removes `Repo::rules_when`", collisions[97])
        self.assertIn("`AgentDeny` & 23 more", collisions[9])
        self.assertEqual(len(notes), 2)
        self.assertIn("4 more", notes[0])
        self.assertIn("tools/check_it.py", notes[1])
        self.assertEqual(m.rivet_says("**1 file(s) changed**\n\n### CI results\n\n- `t`: ok\n- ...and 2 more\n"), ({}, []))
        self.assertEqual(m.rivet_says(""), ({}, []))

    def test_an_answer_names_the_pr_and_says_something(self):
        for body in ("Rivet: #97: it merges first, then I rename the call.",
                     "x\r\n- **Rivet:** #9 and #97 only share a comment\r\n",
                     "rivet: talked to the author of https://github.com/o/r/pull/97 today",
                     "- [x] Rivet: #97 merges before this", "2. Rivet: #97 merges before this",
                     # A line that only counts doesn't hide the answer below it.
                     "Rivet: 2 collisions, #97 and #9\nRivet: #97: it merges first"):
            self.assertTrue(m.answered(97, body), body)
        for body in ("", "Rivet: 6 files changed, 3 consumers, 2 unknowns", "Rivet: #97", "Rivet: #97 is ok",
                     "Rivet: #97: https://github.com/a-b/c/pull/97", "Rivet: #979: it merges first, then I rename",
                     "See #97: it merges first, then I rename the call", "Passport: #97: read it all, nothing to do",
                     "<!-- Rivet: #97: what you did about it -->", "<!--\nRivet: #97: what you did about it\n-->",
                     "Rivet: #97: <what you did about it>", "Rivet: Dashboard#97 merges first, no overlap", "Rivet: #9: it merges\n#97 comes later on"):
            self.assertFalse(m.answered(97, body), body)


class Main(unittest.TestCase):
    def run_main(self, head_repo, code=0, behind=0, required=(), statuses=GATE_OK, checks=GREEN,
                 gate_now="success", body="", others=None, argv=()):
        self.calls = calls = []
        pr = dict(OPEN, body=body, head={"sha": "a" * 40, "ref": "release", "repo": {"full_name": head_repo}},
                  base={"ref": "main", "repo": {"full_name": "ROMAGroup/X"}})

        def gh(*args):
            calls.append(args)
            path = [a for a in args if a.startswith("repos/")][0]
            if path.endswith("/pulls/12"):
                return pr
            if "/pulls/" in path and args[0] != "-X":
                return {"state": others[int(path.rsplit("/", 1)[1])]}
            size = 100 if "per_page=100" in path else 30  # as GitHub pages them
            if "/check-runs" in path:
                return {"check_runs": checks[:size]}
            if "/statuses" in path:
                return statuses[:size]
            if "/compare/" in path:  # the other way round, behind is ahead
                self.assertTrue(path.endswith("/compare/main..." + "a" * 40), path)
                return {"behind_by": behind}
            if path.endswith("/branches/main"):
                return {"protection": {"required_status_checks": {"contexts": list(required)}}}
            return None

        old_gh, old_argv, old_gate = m.gh, sys.argv, m.gate_now
        m.gate_now = lambda repo, n: gate_now
        m.gh, sys.argv = gh, ["merge_pr.py", "--repo", "ROMAGroup/X", "--pr", "12", *argv]
        try:
            with contextlib.redirect_stdout(io.StringIO()) as self.out:
                self.assertEqual(m.main(), code)
        finally:
            m.gh, sys.argv, m.gate_now = old_gh, old_argv, old_gate
        return [c for c in calls if c[:2] == ("-X", "DELETE")]

    def test_a_refusal_never_reaches_the_merge(self):
        # Every rule, through main(): what GitHub would let an admin skip.
        pending = [{"context": "review-gate", "state": "pending", "description": "waiting for review"}]
        failed = [{"name": "check", "status": "completed", "conclusion": "failure"}]
        for bad in ({"behind": 1}, {"required": ["server"]}, {"statuses": pending},
                    {"statuses": []}, {"checks": failed}, {"checks": []},
                    # The red one comes after GitHub's default page of 30.
                    {"checks": GREEN * 30 + failed},
                    {"statuses": GATE_OK * 30 + [{"context": "ci/x", "state": "failure"}]},
                    # A refusal recorded after the status went green.
                    {"gate_now": "failure"}, {"gate_now": "pending"}):
            self.run_main("ROMAGroup/X", code=1, **bad)
            self.assertEqual([c for c in self.calls if c[0] == "-X"], [], bad)
        self.run_main("ROMAGroup/X", argv=["--dry-run"])  # may merge, only asked
        self.assertEqual([c for c in self.calls if c[0] == "-X"], [])
        self.run_main("ROMAGroup/X", required=[GREEN[0]["name"], "review-gate"])
        merge = [c for c in self.calls if c[:2] == ("-X", "PUT")]
        self.assertEqual(len(merge), 1)
        self.assertIn("merge_method=squash", merge[0])
        self.assertIn("sha=" + "a" * 40, merge[0])  # the head that was judged

    def test_a_collision_nobody_answered_is_refused(self):
        def passport(summary, id=5):
            return {"name": m.PASSPORT, "status": "completed", "conclusion": "neutral", "id": id,
                    "output": {"summary": summary}}
        flagged, both = GREEN + [passport(SUMMARY)], {97: "open", 9: "open"}
        self.run_main("ROMAGroup/X", code=1, checks=flagged, others=both, body="Rivet: #9: they only share a comment")
        self.assertIn("possible collision with #97", self.out.getvalue())
        self.assertNotIn("collision with #9 ", self.out.getvalue())
        self.assertIn("note: Rivet says: No test file imports", self.out.getvalue())
        self.assertEqual([c for c in self.calls if c[0] == "-X"], [])
        # The refusal itself, pasted into the description, is no answer.
        self.run_main("ROMAGroup/X", code=1, checks=flagged, others=both, body=self.out.getvalue())
        self.assertIn("possible collision with #97", self.out.getvalue())
        # Answered, closed since, or gone from Rivet's latest look: merges.
        self.run_main("ROMAGroup/X", checks=flagged, others=both, body="Rivet: #9 and #97 share only a comment")
        self.run_main("ROMAGroup/X", checks=flagged, others={97: "closed", 9: "closed"})
        self.run_main("ROMAGroup/X", checks=GREEN + [passport("", 6), passport(SUMMARY)])
        self.assertNotIn("note:", self.out.getvalue())
        self.run_main("ROMAGroup/X")
        self.assertIn("note: Rivet has not posted", self.out.getvalue())

    def test_branch_in_the_same_repo_is_deleted(self):
        self.assertEqual(self.run_main("ROMAGroup/X"),
                         [("-X", "DELETE", "repos/ROMAGroup/X/git/refs/heads/release")])

    def run_records(self, looks, code=0, files=None, argv=(), lag=1, fail=lambda path, looks: False):
        """main() on an AgentEvals PR. looks: (behind_by, check state) for
        each head the branch has in turn; updating it moves to the next,
        `lag` looks later. fail: the calls GitHub refuses. files: what the PR
        changes, or a list per look."""
        calls, slept, at, asked = [], [], [0], []
        files = files or [{"filename": "reviews/approvals/a.json", "status": "added"}]

        def gh(*args):
            calls.append(args)
            path = [a for a in args if a.startswith("repos/")][0]
            behind, states = looks[at[0]]
            if fail(path, len(slept)):
                raise m.subprocess.CalledProcessError(1, "gh", "", "HTTP 422: merge conflict")
            if path.endswith("/update-branch"):
                self.assertIn(f"expected_head_sha={'abc'[at[0]] * 40}", args)
                asked.append(len(slept) + lag)
            if path.endswith("/pulls/7"):
                return dict(OPEN, head={"sha": "abc"[at[0]] * 40, "ref": "r", "repo": {"full_name": "ROMAGroup/AgentEvals"}},
                            base={"ref": "main"})
            if "/files" in path:
                return files[min(len(slept), len(files) - 1)] if isinstance(files[0], list) else files
            if "/check-runs" in path:
                state = states[0] if len(states) == 1 else states.pop(0)
                done = state in ("success", "failure", "cancelled")
                return {"check_runs": [{"name": "check", "app": {"slug": "github-actions"},
                                        "status": "completed" if done else state, "conclusion": state if done else None},
                                       # Its warnings are about code: a record needs no answer.
                                       {"name": m.PASSPORT, "id": 1, "status": "completed", "conclusion": "neutral",
                                        "output": {"summary": SUMMARY}}]}
            if "/actions/runs?" in path:
                return {"workflow_runs": []}
            return {"behind_by": behind} if "/compare/" in path else GATE_OK if "/statuses" in path else {"state": "open"}

        def sleep(seconds):
            slept.append(seconds)
            if len(slept) in asked:
                at[0] += 1

        old = m.gh, sys.argv, m.gate_now, m.time.sleep
        m.gh, m.gate_now, m.time.sleep = gh, lambda repo, n: "success", sleep
        sys.argv = ["merge_pr.py", "--repo", "ROMAGroup/AgentEvals", "--pr", "7", *argv]
        try:
            with contextlib.redirect_stdout(io.StringIO()) as self.out:
                self.assertEqual(m.main(), code)
        finally:
            m.gh, sys.argv, m.gate_now, m.time.sleep = old
        puts = [[a for a in c if a.startswith("repos/")][0].rsplit("/", 1)[1] for c in calls if c[:2] == ("-X", "PUT")]
        return puts, len(slept)

    def test_a_record_only_pr_is_brought_up_to_date_and_merged(self):
        self.assertEqual(self.run_records([(0, ["success"])]), (["merge"], 0))
        self.assertEqual(self.run_records([(2, ["success"]), (0, ["queued", "in_progress", "success"])]),
                         (["update-branch", "merge"], 3))
        # GitHub updates the branch a moment later: asked for once, not twice.
        self.assertEqual(self.run_records([(2, ["success"]), (0, ["success"])], lag=2), (["update-branch", "merge"], 2))
        # Another record merged meanwhile: once more.
        self.assertEqual(self.run_records([(2, ["success"]), (1, ["queued"]), (0, ["success"])]),
                         (["update-branch", "update-branch", "merge"], 2))

    def test_when_waiting_is_pointless(self):
        pending = [{"context": "review-gate", "state": "pending"}]
        self.assertFalse(m.hopeless(OPEN, GREEN, pending))
        for pr, statuses in (({**OPEN, "state": "closed"}, []), ({**OPEN, "draft": True}, []),
                             (OPEN, [{"context": "review-gate", "state": "failure"}])):
            self.assertTrue(m.hopeless(pr, GREEN, statuses), (pr, statuses))

    def test_waiting_for_a_record_only_pr_ends(self):
        self.assertEqual(self.run_records([(2, ["success"]), (0, ["queued", "failure"])], code=1), (["update-branch"], 2))
        self.assertEqual(self.run_records([(2, ["success"])], code=1, argv=["--dry-run"]), ([], 0))
        old, m.WAIT = m.WAIT, -1
        try:
            self.assertEqual(self.run_records([(0, ["queued"])], code=1), ([], 0))
        finally:
            m.WAIT = old
        # Anything but new records is reviewed work: its author merges main in.
        code = [{"filename": "harness/run.py", "status": "modified"}]
        self.assertEqual(self.run_records([(2, ["success"])], code=1, files=code), ([], 0))
        # A full page of files: there may be more, so it isn't taken as records only.
        many = [{"filename": f"reviews/batches/{i}.json", "status": "added"} for i in range(100)]
        self.assertEqual(self.run_records([(2, ["success"])], code=1, files=many), ([], 0))
        # Nor is it once somebody pushes code to it during the wait.
        records = [{"filename": "reviews/approvals/a.json", "status": "added"}]
        self.assertEqual(self.run_records([(2, ["success"]), (1, ["queued"])], code=1, files=[records, records + code]),
                         (["update-branch"], 1))

    def test_what_github_refuses_while_waiting(self):
        # One failed read is looked at again; before the wait it ends the run.
        self.assertEqual(self.run_records([(2, ["success"]), (0, ["success"])],
                                          fail=lambda path, looks: looks == 1 and "/check-runs" in path),
                         (["update-branch", "merge"], 2))
        with self.assertRaises(m.subprocess.CalledProcessError):
            self.run_records([(0, ["success"])], fail=lambda path, looks: "/check-runs" in path)
        # A conflict with main is said, not waited for.
        self.assertEqual(self.run_records([(2, ["success"])], code=1, fail=lambda path, looks: "/update-branch" in path),
                         (["update-branch"], 0))
        self.assertIn("can't update the branch: HTTP 422: merge conflict", self.out.getvalue())
        # Reads that keep failing end with the time.
        old, clock = m.time.monotonic, iter(range(0, 10_000, 100))
        m.time.monotonic = lambda: next(clock)
        try:
            with self.assertRaises(m.subprocess.CalledProcessError):
                self.run_records([(2, ["success"]), (0, ["success"])],
                                 fail=lambda path, looks: looks >= 1 and "/check-runs" in path)
        finally:
            m.time.monotonic = old
        # The old head's checks, cancelled by the update, don't end the wait.
        self.assertEqual(self.run_records([(2, ["success", "cancelled"]), (0, ["success"])], lag=2),
                         (["update-branch", "merge"], 2))

    def test_the_gate_is_asked_again_from_the_records_and_posts_nothing(self):
        # gate_now() end to end but for GitHub and the clone: the refusal is
        # in AgentEvals, the status on the head is still green.
        from types import SimpleNamespace as Out
        sent, clones, used = [], set(), set()
        record = {"schema": m.review_gate.SCHEMA, "repo": "ROMAGroup/X", "pr": 12, "head_sha": "a" * 40,
                  "reviewer": "session_other", "reviewed_at": "2026-12-21T10:00:00Z", "notes": ""}

        def run(args, **kw):
            sent.append(args)
            if args[:2] == ["git", "clone"]:
                clones.add(args[-1])
                return Out(returncode=0)
            used.add(m.os.environ.get("GATE_GIT"))
            path = args[2].split("?")[0]
            answers = {
                "repos/ROMAGroup/X/pulls/12": {"head": {"sha": "a" * 40}, "base": {"ref": "main"},
                                               "body": "https://claude.ai/code/session_me"},
                "repos/ROMAGroup/X/pulls/12/files": [], "repos/ROMAGroup/X/pulls/12/commits": [],
                "repos/ROMAGroup/AgentEvals/git/trees/HEAD:reviews/approvals": {"tree": [
                    {"path": "romagroup-x-12-aaaaaaaaaaaa.json", "type": "blob", "sha": "b"}]},
                "repos/ROMAGroup/AgentEvals/git/blobs/b": {"content": base64.b64encode(
                    json.dumps(record).encode()).decode()}}
            return Out(returncode=0, stdout=json.dumps(answers[path]), stderr="")
        with mock.patch.object(m.subprocess, "run", run), contextlib.redirect_stderr(io.StringIO()):
            for result, state in (("changes-requested", "failure"), ("pass", "success")):
                record["result"] = result
                self.assertEqual(m.gate_now("ROMAGroup/X", 12), state)
        self.assertFalse([a for a in sent if a[0] == "gh" and len(a) != 3])  # plain reads only
        self.assertNotIn("GATE_GIT", m.os.environ)
        self.assertEqual(used, clones)  # replayed with git, not the weaker patch comparison

    def test_fork_pr_never_deletes_a_same_named_base_branch(self):
        # The head branch lives in the fork; ROMAGroup/X's own `release`
        # branch is a different branch and must survive the merge.
        self.assertEqual(self.run_main("someone/X"), [])


class PutRecord(unittest.TestCase):
    """--record, on a small GitHub that remembers what it is told."""
    FILE = "reviews/approvals/romagroup-x-12-aaaaaaaaaaaa.json"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "rec.json"
        self.write("pass")
        self.branches = {"main": {}}  # name: {file: text} it adds to an empty main
        self.ahead, self.prs, self.landed, self.dispatched, self.gate = {}, {}, [], [], [{"id": 1, "state": "pending"}]
        self.wrong, self.land_code = [], 0

    def write(self, result):
        self.path.write_text(json.dumps({"repo": "ROMAGroup/X", "pr": 12, "head_sha": "a" * 40, "result": result,
                                         "reviewer": "session_9"}))

    def gh(self, *args):
        path = [a for a in args if a.startswith("repos/")][0]
        given = dict(a.split("=", 1) for f, a in zip(args, args[1:]) if f == "-f")
        verb = args[1] if args[0] == "-X" else "GET"
        missing = m.subprocess.CalledProcessError(1, "gh", "", "gh: Not Found (HTTP 404)")
        if path == "repos/ROMAGroup/X/pulls/12":
            return {"head": {"sha": "a" * 40, "ref": "mine"}}
        if "/statuses" in path:
            return [dict(s, context="review-gate") for s in self.gate]
        if path.endswith("/dispatches"):
            self.dispatched.append(path.split("/")[-2])
            self.gate.append({"id": 2, "state": "success"})
            return None
        where, _, what = path.removeprefix("repos/ROMAGroup/AgentEvals/").partition("/")
        if where == "contents":
            name, branch = what.split("?ref=")
            if name not in self.branches.get(branch, {}):
                raise missing
            return {"content": base64.b64encode(self.branches[branch][name].encode()).decode()}
        if path.split("?")[0].endswith("/pulls"):
            if verb == "POST":
                self.prs[given["head"]] = 500
                self.body = given["body"]
                return {"number": 500}
            branch = path.split(":")[-1]
            return [{"number": self.prs[branch]}] if branch in self.prs else []
        if where == "compare":
            return {"ahead_by": self.ahead.get(what.split("...")[1], 0)}
        if where == "git" and verb == "GET":
            branch = what.removeprefix("ref/heads/")
            if branch not in self.branches:
                raise missing
            return {"object": {"sha": "m"}}
        if where == "pulls" and "/files" in what:
            return [{"filename": f, "status": "added"} for f in self.branches[next(iter(self.prs))]]
        raise AssertionError(args)

    def push(self, repo, branch, file, text, message):
        self.assertEqual(repo, "ROMAGroup/AgentEvals")
        self.branches[branch], self.message = {file: text.decode()}, message

    def main(self, *more, repo="ROMAGroup/X"):
        def land(repo, n, dry_run=False):
            self.landed.append((repo, n))
            return self.land_code if repo.endswith("AgentEvals") else 0
        with mock.patch.object(m, "gh", self.gh), mock.patch.object(m, "land", land), \
                mock.patch.object(m, "push_file", self.push), mock.patch.object(m.review_record, "problems", lambda rec: self.wrong), \
                mock.patch.object(m.time, "sleep", lambda s: None), \
                mock.patch.object(sys, "argv", ["merge_pr.py", "--repo", repo, "--pr", "12", "--record", str(self.path), *more]), \
                contextlib.redirect_stdout(io.StringIO()) as self.out:
            return m.main()

    def test_record_gate_and_merge_in_one_go(self):
        self.assertEqual(self.main(), 0)
        self.assertEqual(self.landed, [("ROMAGroup/AgentEvals", 500), ("ROMAGroup/X", 12)])
        self.assertEqual(self.branches["mine"], {self.FILE: self.path.read_text()})
        self.assertEqual(self.dispatched, ["review-gate.yml"])
        for text in (self.message, self.body):
            self.assertIn("Claude-Session: https://claude.ai/code/session_9", text)
        self.assertIn("X #12 passes at aaaaaaaa", self.message)

    def test_a_branch_that_was_merged_before_is_used_again(self):
        self.branches["other"] = {"old": "x"}
        self.assertEqual(self.main("--record-branch", "other"), 0)
        self.assertEqual(self.branches["other"], {self.FILE: self.path.read_text()})

    def test_a_record_never_goes_on_main_itself(self):
        # A fork's pull request can come from a branch called main.
        with self.assertRaisesRegex(SystemExit, "a branch of its own"):
            self.main("--record-branch", "main")
        self.assertEqual((self.branches, self.landed), ({"main": {}}, []))

    def test_a_false_record_goes_nowhere(self):
        self.wrong = ["run 5 ended failure, not success"]
        with self.assertRaisesRegex(SystemExit, "run 5 ended failure"):
            self.main()
        self.assertEqual((self.branches, self.landed), ({"main": {}}, []))

    def test_a_record_about_something_else_is_refused(self):
        with self.assertRaisesRegex(SystemExit, "is about ROMAGroup/X#12, not ROMAGroup/Y#12"):
            with mock.patch.object(self, "gh", lambda *a: {"head": {"ref": "mine"}}):
                self.main(repo="ROMAGroup/Y")
        self.assertEqual(self.landed, [])

    def test_a_refusal_is_recorded_and_the_pr_stays_open(self):
        self.write("changes-requested")
        self.gate[0]["state"] = "success"  # from an earlier pass: it must turn red now
        self.assertEqual(self.main(), 0)
        self.assertEqual(self.landed, [("ROMAGroup/AgentEvals", 500)])
        self.assertIn("needs changes", self.message)
        self.assertEqual(self.dispatched, ["review-gate.yml"])

    def test_other_work_on_the_branch_is_never_touched(self):
        self.branches["mine"], self.ahead["mine"] = {"harness/a.py": "work"}, 3
        with self.assertRaisesRegex(SystemExit, "3 commit"):
            self.main()
        self.prs["mine"] = 44
        with self.assertRaisesRegex(SystemExit, "#44 is open from mine"):
            self.main()
        # Not even when the record is on it too.
        self.branches["mine"][self.FILE] = self.path.read_text()
        with self.assertRaisesRegex(SystemExit, "#44 is open from mine"):
            self.main()
        self.assertEqual(self.branches["mine"]["harness/a.py"], "work")
        self.assertEqual(self.landed, [])

    def test_a_second_try_goes_on_where_the_first_stopped(self):
        self.land_code = 1
        self.assertEqual(self.main(), 1)
        self.assertEqual((self.landed, self.dispatched), ([("ROMAGroup/AgentEvals", 500)], []))
        self.land_code = 0
        self.assertEqual(self.main(), 0)  # its PR is still open
        self.assertEqual(self.landed[-2:], [("ROMAGroup/AgentEvals", 500), ("ROMAGroup/X", 12)])
        self.branches["main"] = self.branches.pop("mine")
        self.prs.clear()
        self.landed.clear()
        self.assertEqual(self.main(), 0)  # main has the record, and the gate has said yes
        self.assertEqual((self.landed, len(self.dispatched)), ([("ROMAGroup/X", 12)], 1))
        self.branches["main"][self.FILE] += " "
        with self.assertRaisesRegex(SystemExit, "never edited"):
            self.main()

    def test_the_record_is_pushed_with_git_and_never_by_force(self):
        def git(*args):
            return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True,
                                  capture_output=True, text=True).stdout
        there = self.path.parent / "there"
        git("init", "-q", "-b", "main", str(there))
        (there / "old").write_text("old")
        git("-C", str(there), "add", "-A")
        git("-C", str(there), "commit", "-qm", "one")
        git("-C", str(there), "branch", "merged-before")
        git("-C", str(there), "commit", "-qm", "two", "--allow-empty")
        with mock.patch.object(m, "REMOTE", "file://" + str(there)), mock.patch.dict(
                os.environ, {f"GIT_{who}_{what}": "t" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}):
            for branch in ("new", "merged-before"):
                m.push_file("o/r", branch, "a/b.json", b"{}", "Title\n\nbody")
                self.assertEqual(git("-C", str(there), "log", "-2", "--format=%B", branch).split("\n")[:3], ["Title", "", "body"])
                self.assertEqual(git("-C", str(there), "diff", "--name-status", "main", branch), "A\ta/b.json\n")
            # Somebody else's commit came in between.
            with self.assertRaises(subprocess.CalledProcessError) as e:
                m.push_file("o/r", "new", "a/c.json", b"{}", "Title")
            self.assertIn("rejected", e.exception.stderr)
        # What went wrong is said, without a traceback.
        r = subprocess.run([sys.executable, m.__file__, "--repo", "o/r", "--pr", "1"], capture_output=True, text=True,
                           env=dict(os.environ, PATH=str(self.stand_in("echo 'gh: use git push instead' >&2; exit 1"))))
        self.assertEqual((r.returncode, "use git push instead" in r.stderr, "Traceback" in r.stderr), (1, True, False), r.stderr)

    def stand_in(self, does):
        (self.path.parent / "gh").write_text(f"#!/bin/sh\n{does}\n")
        (self.path.parent / "gh").chmod(0o755)
        return self.path.parent

    def test_a_gate_that_says_nothing_new_is_not_waited_for_forever(self):
        clock = iter(range(0, 10_000, 100))
        with mock.patch.object(m.time, "monotonic", lambda: next(clock)), \
                mock.patch.object(self, "gate", mock.MagicMock(__iter__=lambda s: iter([{"id": 1, "state": "pending"}]))):
            self.assertEqual(self.main(), 0)
        self.assertIn("the gate said nothing new", self.out.getvalue())

    def test_the_handbooks_own_gate_has_another_name(self):
        seen = []

        def gh(*args):
            seen.append(args)
            return {"head": {"sha": "s"}} if "/pulls/" in args[-1] else [] if "statuses" in args[-1] else None
        clock = iter(range(0, 10_000, 100))
        with mock.patch.object(m, "gh", gh), mock.patch.object(m.time, "sleep", lambda s: None), \
                mock.patch.object(m.time, "monotonic", lambda: next(clock)), contextlib.redirect_stdout(io.StringIO()):
            m.ask_gate("ROMAGroup/DevelopmentHandbook", 3, True)
        self.assertTrue(any("/workflows/gate.yml/dispatches" in a for c in seen for a in c))


if __name__ == "__main__":
    unittest.main()
