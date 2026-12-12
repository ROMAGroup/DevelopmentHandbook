import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import merge_pr as m  # noqa: E402

OPEN = {"state": "open", "draft": False}
GREEN = [{"name": "check", "status": "completed", "conclusion": "success"}]
GATE_OK = [{"context": "review-gate", "state": "success", "description": "small"}]


class Blockers(unittest.TestCase):
    def test_all_green_may_merge(self):
        self.assertEqual(m.blockers(OPEN, GREEN, GATE_OK, 0), [])

    def test_green_gate_job_with_pending_gate_status_is_refused(self):
        # What happened to SourceControl #32 and #33.
        checks = GREEN + [{"name": "gate / review-gate", "status": "completed", "conclusion": "success"}]
        statuses = [{"context": "review-gate", "state": "pending",
                     "description": "888 lines: waiting for independent review"}]
        why = m.blockers(OPEN, checks, statuses, 0)
        self.assertTrue(any("review-gate is pending" in w for w in why), why)

    def test_missing_gate_status_is_refused(self):
        self.assertTrue(m.blockers(OPEN, GREEN, [], 0))

    def test_failed_or_running_check_is_refused(self):
        for c in ({"name": "x", "status": "in_progress", "conclusion": None},
                  {"name": "x", "status": "completed", "conclusion": "failure"}):
            self.assertTrue(m.blockers(OPEN, GREEN + [c], GATE_OK, 0), c)

    def test_no_checks_yet_is_refused(self):
        self.assertTrue(m.blockers(OPEN, [], GATE_OK, 0))

    def test_behind_draft_or_closed_is_refused(self):
        self.assertTrue(m.blockers(OPEN, GREEN, GATE_OK, 2))
        self.assertTrue(m.blockers({"state": "open", "draft": True}, GREEN, GATE_OK, 0))
        self.assertTrue(m.blockers({"state": "closed"}, GREEN, GATE_OK, 0))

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


if __name__ == "__main__":
    unittest.main()
