"""Tests for the handbook's tools. Run: python3 -m unittest discover -s tools"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ci_budget  # noqa: E402
import repo_standard  # noqa: E402


def job(name, start, end, status="completed", conclusion="success", steps=()):
    stamp = lambda s: None if s is None else f"2026-01-01T00:{s // 60:02d}:{s % 60:02d}Z"
    return {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": stamp(start),
        "completed_at": stamp(end),
        "steps": [
            {"name": n, "started_at": stamp(a), "completed_at": stamp(b)} for n, a, b in steps
        ],
    }


SELF = job("budget / ci-budget", 100, None, status="in_progress", conclusion=None)


class CiBudget(unittest.TestCase):
    def run_it(self, jobs, baseline=(), max_job=300, max_run=600):
        return ci_budget.evaluate(jobs, list(baseline), max_job, max_run)

    def test_fast_run_passes_and_ignores_itself(self):
        errors, warnings, rows, total = self.run_it([job("check", 0, 60), job("web", 0, 20), SELF])
        self.assertEqual((errors, warnings), ([], []))
        self.assertEqual([r[0] for r in rows], ["check", "web"])  # slowest first
        self.assertEqual(total, 60)

    def test_slow_job_fails(self):
        errors, _, _, _ = self.run_it([job("check", 0, 301), SELF])
        self.assertEqual(len(errors), 1)
        self.assertIn("'check' took 301s", errors[0])

    def test_job_exactly_at_budget_passes(self):
        self.assertEqual(self.run_it([job("check", 0, 300), SELF])[0], [])

    def test_long_run_fails_even_when_every_job_fits(self):
        jobs = [job("a", 0, 250), job("b", 250, 500), job("c", 500, 750), SELF]
        errors, _, _, total = self.run_it(jobs)
        self.assertEqual(total, 750)
        self.assertEqual(len(errors), 1)
        self.assertIn("the run took 750s", errors[0])

    def test_job_outside_needs_fails(self):
        jobs = [job("check", 0, 10), job("sneaky", 0, None, status="in_progress"), SELF]
        errors, _, _, _ = self.run_it(jobs)
        self.assertEqual(len(errors), 1)
        self.assertIn("'sneaky' was still running", errors[0])

    def test_skipped_jobs_are_not_measured(self):
        jobs = [job("web", 5, 5, conclusion="skipped"), job("check", 0, 10), SELF]
        _, _, rows, _ = self.run_it(jobs)
        self.assertEqual([r[0] for r in rows], ["check"])

    def test_failed_jobs_are_still_measured(self):
        errors, _, rows, _ = self.run_it([job("check", 0, 400, conclusion="failure"), SELF])
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(errors), 1)

    def test_much_slower_than_usual_warns_but_passes(self):
        baseline = [[job("check", 0, s)] for s in (40, 50, 60)]
        errors, warnings, rows, _ = self.run_it([job("check", 0, 120), SELF], baseline)
        self.assertEqual(errors, [])
        self.assertEqual(len(warnings), 1)
        self.assertIn("usually takes 50s", warnings[0])
        self.assertEqual(rows[0][2], 50)

    def test_small_or_noisy_slowdowns_do_not_warn(self):
        baseline = [[job("check", 0, 50), job("tiny", 0, 5)]]
        jobs = [job("check", 0, 95), job("tiny", 0, 30), SELF]  # under 2x; under 30s more
        self.assertEqual(self.run_it(jobs, baseline)[1], [])

    def test_slowest_step_is_named(self):
        steps = [("checkout", 0, 2), ("cargo test", 2, 40), ("post", 40, 41)]
        _, _, rows, _ = self.run_it([job("check", 0, 41, steps=steps), SELF])
        self.assertEqual(rows[0][3], "cargo test (38s)")

    def test_report_ends_with_a_verdict(self):
        errors, warnings, rows, total = self.run_it([job("check", 0, 301), SELF])
        text = ci_budget.report(errors, warnings, rows, total, 300, 600)
        self.assertTrue(text.endswith("FAILED: 1 jobs, 1 over budget"))


class ContextBudget(unittest.TestCase):
    def problems(self, size):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "AGENTS.md").write_text("x" * size, encoding="utf-8")
            return repo_standard.context_errors(Path(d))

    def test_agents_file_at_the_limit_passes(self):
        self.assertEqual(self.problems(repo_standard.AGENTS_MAX_BYTES), [])

    def test_agents_file_over_the_limit_fails(self):
        errors = self.problems(repo_standard.AGENTS_MAX_BYTES + 1)
        self.assertEqual(len(errors), 1)
        self.assertIn("AGENTS.md is", errors[0])

    def test_size_is_counted_in_bytes_not_characters(self):
        with tempfile.TemporaryDirectory() as d:
            text = "é" * (repo_standard.AGENTS_MAX_BYTES // 2 + 1)
            (Path(d) / "AGENTS.md").write_text(text, encoding="utf-8")
            self.assertEqual(len(repo_standard.context_errors(Path(d))), 1)


if __name__ == "__main__":
    unittest.main()
