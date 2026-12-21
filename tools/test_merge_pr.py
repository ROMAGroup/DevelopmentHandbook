import base64
import contextlib
import io
import sys
import unittest
from pathlib import Path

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


class Main(unittest.TestCase):
    def run_main(self, head_repo, code=0, behind=0, required=(), statuses=GATE_OK, checks=GREEN,
                 gate_now="success"):
        self.calls = calls = []
        pr = dict(OPEN, head={"sha": "a" * 40, "ref": "release", "repo": {"full_name": head_repo}},
                  base={"ref": "main", "repo": {"full_name": "ROMAGroup/X"}})

        def gh(*args):
            calls.append(args)
            path = [a for a in args if a.startswith("repos/")][0]
            if path.endswith("/pulls/12"):
                return pr
            if "/check-runs" in path:
                return {"check_runs": checks}
            if "/statuses" in path:
                return statuses
            if "/compare/" in path:
                return {"behind_by": behind}
            if path.endswith("/branches/main"):
                return {"protection": {"required_status_checks": {"contexts": list(required)}}}
            return None

        old_gh, old_argv, old_gate = m.gh, sys.argv, m.gate_now
        m.gate_now = lambda repo, n: gate_now
        m.gh, sys.argv = gh, ["merge_pr.py", "--repo", "ROMAGroup/X", "--pr", "12"]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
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
                    # A refusal recorded after the status went green.
                    {"gate_now": "failure"}, {"gate_now": "pending"}):
            self.run_main("ROMAGroup/X", code=1, **bad)
            self.assertEqual([c for c in self.calls if c[0] == "-X"], [], bad)
        self.run_main("ROMAGroup/X", required=[GREEN[0]["name"], "review-gate"])
        merge = [c for c in self.calls if c[:2] == ("-X", "PUT")]
        self.assertEqual(len(merge), 1)
        self.assertIn("merge_method=squash", merge[0])
        self.assertIn("sha=" + "a" * 40, merge[0])  # the head that was judged

    def test_branch_in_the_same_repo_is_deleted(self):
        self.assertEqual(self.run_main("ROMAGroup/X"),
                         [("-X", "DELETE", "repos/ROMAGroup/X/git/refs/heads/release")])

    def test_the_gate_is_asked_again_from_the_records_and_posts_nothing(self):
        # gate_now() end to end but for GitHub and the clone: the refusal is
        # in AgentEvals, the status on the head is still green.
        import json
        from unittest import mock
        from types import SimpleNamespace as Out
        sent = []
        record = {"schema": m.review_gate.SCHEMA, "repo": "ROMAGroup/X", "pr": 12, "head_sha": "a" * 40,
                  "reviewer": "session_other", "reviewed_at": "2026-12-21T10:00:00Z", "notes": ""}

        def run(args, **kw):
            sent.append(args)
            if args[:2] == ["git", "clone"]:
                return Out(returncode=0)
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

    def test_fork_pr_never_deletes_a_same_named_base_branch(self):
        # The head branch lives in the fork; ROMAGroup/X's own `release`
        # branch is a different branch and must survive the merge.
        self.assertEqual(self.run_main("someone/X"), [])


if __name__ == "__main__":
    unittest.main()
