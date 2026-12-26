"""Tests for the handbook's tools. Run: python3 -m unittest discover -s tools"""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check  # noqa: E402
import ci_budget  # noqa: E402
import repo_standard  # noqa: E402


def job(name, start, end, status="completed", conclusion="success", steps=(), attempt=None, created=None):
    stamp = lambda s: None if s is None else f"2026-01-01T00:{s // 60:02d}:{s % 60:02d}Z"
    return {
        "name": name,
        "run_attempt": attempt,
        "status": status,
        "conclusion": conclusion,
        "created_at": stamp(created),
        "started_at": stamp(start),
        "completed_at": stamp(end),
        "steps": [
            {"name": n, "started_at": stamp(a), "completed_at": stamp(b)} for n, a, b in steps
        ],
    }


SELF = job("budget / ci-budget", 100, None, status="in_progress", conclusion=None)


class CiBudget(unittest.TestCase):
    def run_it(self, jobs, baseline=(), max_job=300, max_run=600, attempt=None):
        return ci_budget.evaluate(jobs, list(baseline), max_job, max_run, attempt)

    def test_fast_run_passes_and_ignores_itself(self):
        errors, warnings, rows, total = self.run_it([job("check", 0, 60), job("web", 0, 20), SELF])
        self.assertEqual((errors, warnings), ([], []))
        self.assertEqual([r[0] for r in rows], ["check", "web"])  # slowest first
        self.assertEqual(total, 60)

    def test_slow_job_fails(self):
        errors, _, _, _ = self.run_it([job("check", 0, 301), SELF])
        self.assertEqual(len(errors), 1)
        self.assertIn("'check' took 301s", errors[0])

    def test_failed_needed_job_fails_the_budget(self):
        # A job only `needs` makes binding, like Dashboard's no-python, must
        # not pass because ci-budget is the required check (Review-Finding:
        # 2026-12-18-dashboard-47-no-python-not-binding).
        for bad in ("failure", "timed_out", "cancelled"):
            errors, _, _, _ = self.run_it([job("no-python", 0, 5, conclusion=bad), job("web", 0, 20), SELF])
            self.assertEqual(len(errors), 1, bad)
            self.assertIn(f"job 'no-python' ended {bad}", errors[0])
        for ok in ("success", "skipped", "neutral"):
            self.assertEqual(self.run_it([job("lint", 0, 5, conclusion=ok), SELF])[0], [], ok)

    def test_failed_job_without_times_still_fails(self):
        # A needed job that failed or was cancelled before GitHub stamped its
        # start or end time is not measured, but must still fail the run.
        for bad in ("failure", "cancelled"):
            for missing in ("started_at", "completed_at"):
                j = job("no-python", 0, 5, conclusion=bad)
                j[missing] = None
                errors = self.run_it([j, SELF])[0]
                self.assertEqual(errors, [f"job 'no-python' ended {bad}; fix it before merging."], (bad, missing))

    def test_job_exactly_at_budget_passes(self):
        self.assertEqual(self.run_it([job("check", 0, 300), SELF])[0], [])

    def test_long_run_fails_even_when_every_job_fits(self):
        jobs = [job("a", 0, 250), job("b", 250, 500), job("c", 500, 750), SELF]
        errors, _, _, total = self.run_it(jobs)
        self.assertEqual(total, 750)
        self.assertEqual(len(errors), 1)
        self.assertIn("the run took 750s", errors[0])

    def test_time_waiting_for_a_runner_between_jobs_is_not_counted(self):
        # 100s of work, then 900s queued, then 100s of work: 200s, not 1100s.
        errors, _, _, total = self.run_it([job("a", 0, 100), job("b", 1000, 1100), SELF])
        self.assertEqual(total, 200)
        self.assertEqual(errors, [])

    def test_jobs_that_start_apart_on_busy_machines_are_not_added_up(self):
        # SourceControl's main, 2026-12-26: 13 jobs, all created at once, got
        # their machines over ten minutes. One was always running: 605s.
        times = [(57, 162), (119, 129), (214, 220), (387, 521), (396, 543), (458, 571), (487, 623),
                 (553, 656), (610, 651), (611, 654), (619, 723), (657, 801), (673, 881)]
        jobs = [job(f"j{i}", a, b, created=0) for i, (a, b) in enumerate(times)]
        errors, _, _, total = self.run_it([*jobs, SELF])
        self.assertEqual((errors, total), ([], 208))
        # One job for which GitHub doesn't say it: the time with a job running.
        jobs[3]["created_at"] = None
        self.assertEqual(self.run_it([*jobs, SELF])[3], 605)

    def test_jobs_that_need_each_other_are_added_up_without_their_waits(self):
        # b needs a, d needs b and c; each waits 100s for a runner. GitHub
        # says b was created a second before a ended.
        jobs = [job("a", 100, 300, created=0), job("b", 400, 650, created=299),
                job("c", 100, 160, created=0), job("d", 750, 950, created=651), SELF]
        errors, _, _, total = self.run_it(jobs)
        self.assertEqual(total, 200 + 250 + 200)
        self.assertEqual(len(errors), 1)
        self.assertIn("the run took 650s, waiting for a runner not counted", errors[0])

    def test_jobs_that_did_not_run_again_keep_their_creation_time(self):
        # "Re-run failed jobs" an hour later: GitHub lists the jobs of the
        # first attempt as created then, after they ended.
        first = [job("a", 100, 380, created=0), job("b", 390, 670, created=0), job("c", 680, 960, created=0)]
        again = [{**j, "created_at": "2026-01-01T00:50:00Z", "run_attempt": 2} for j in first]
        self.assertEqual(self.run_it([*again, SELF], attempt=2)[3], 840)  # unknown: waits count
        jobs = ci_budget.with_created([*again, SELF], first)
        errors, _, rows, total = self.run_it(jobs, attempt=2)
        self.assertEqual((errors, len(rows), total), ([], 3, 280))
        # A job that did run again keeps its own time, and one that needs others still adds up.
        ran = [job("d", 3010, 3300, created=3000), job("e", 3200, 3490, created=3000)]
        jobs = ci_budget.with_created([again[0], *ran, SELF], first)
        self.assertEqual(self.run_it(jobs, attempt=2)[3], 280 + 290)

    def test_a_third_attempt_is_asked_about_in_the_first(self):
        first = [job(n, a, a + 280, created=0) for n, a in (("a", 0), ("b", 281), ("c", 562))]
        late = [{**j, "created_at": "2026-01-01T00:50:00Z"} for j in first]
        attempts = {"1": first, "2": late, "3": late}
        env = {"GITHUB_REPOSITORY": "o/r", "GITHUB_RUN_ID": "5", "GITHUB_RUN_ATTEMPT": "3"}

        def run(fetch):
            with mock.patch.dict(os.environ, env), mock.patch.object(ci_budget, "fetch_baseline", lambda *a: []), \
                    mock.patch.object(ci_budget, "fetch_jobs", fetch), contextlib.redirect_stdout(io.StringIO()):
                return ci_budget.main([])

        def down(repo, run_id, attempt):
            if attempt != "3":
                raise OSError("no answer")
            return attempts[attempt]
        self.assertEqual(run(lambda repo, run_id, attempt: attempts[attempt]), 0)
        self.assertEqual(run(down), 1)  # not known, so the waits count: 840s

    def test_overlapping_jobs_are_counted_once(self):
        jobs = [job("a", 0, 100), job("b", 50, 120), job("c", 60, 70), SELF]
        self.assertEqual(self.run_it(jobs)[3], 120)

    def test_rerun_measures_only_the_jobs_that_ran_again(self):
        # Attempt 2, an hour later, re-ran only "check"; "web" is carried over.
        jobs = [job("web", 0, 400, attempt=1), job("check", 3000, 3060, attempt=2), SELF]
        errors, _, rows, total = self.run_it(jobs, attempt=2)
        self.assertEqual(errors, [])
        self.assertEqual([r[0] for r in rows], ["check"])
        self.assertEqual(total, 60)

    def test_matrix_and_called_jobs_are_measured_and_only_this_job_is_skipped(self):
        jobs = [job("crates (health-report)", 0, 10), job("repo-standard / check", 0, 5), SELF]
        _, _, rows, _ = self.run_it(jobs)
        self.assertEqual([r[0] for r in rows], ["crates (health-report)", "repo-standard / check"])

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
        # Both problems are reported: it failed, and it was over budget.
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("'check' took 400s" in e for e in errors))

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
        self.assertTrue(text.endswith("FAILED: 1 jobs, 1 problems"))


class Api(unittest.TestCase):
    def setUp(self):
        self.saved = (ci_budget.urllib.request.urlopen, ci_budget.time.sleep, dict(ci_budget.os.environ))
        ci_budget.time.sleep = lambda s: None
        ci_budget.os.environ["GITHUB_TOKEN"] = "not-a-real-token"

    def tearDown(self):
        ci_budget.urllib.request.urlopen, ci_budget.time.sleep, env = self.saved
        ci_budget.os.environ.clear()
        ci_budget.os.environ.update(env)

    def serve(self, *answers):
        """Each answer is an exception to raise or a value to return as JSON."""
        import io, json
        calls = []

        def urlopen(req, timeout=None):
            calls.append(req.full_url)
            answer = answers[len(calls) - 1]
            if isinstance(answer, Exception):
                raise answer
            return io.BytesIO(json.dumps(answer).encode())

        ci_budget.urllib.request.urlopen = urlopen
        return calls

    def test_a_dropped_connection_is_retried(self):
        calls = self.serve(ConnectionResetError(), {"jobs": []})
        self.assertEqual(ci_budget.fetch_jobs("o/r", "1"), [])
        self.assertEqual(len(calls), 2)

    def test_a_server_error_is_retried_then_raised(self):
        err = lambda: ci_budget.urllib.error.HTTPError("u", 502, "bad gateway", {}, None)
        calls = self.serve(err(), err(), err())
        with self.assertRaises(ci_budget.urllib.error.HTTPError):
            ci_budget.fetch_jobs("o/r", "1")
        self.assertEqual(len(calls), 3)

    def test_a_client_error_is_not_retried(self):
        calls = self.serve(ci_budget.urllib.error.HTTPError("u", 403, "forbidden", {}, None))
        with self.assertRaises(ci_budget.urllib.error.HTTPError):
            ci_budget.fetch_jobs("o/r", "1")
        self.assertEqual(len(calls), 1)

    def test_jobs_are_read_across_pages_for_the_given_attempt(self):
        page = [{"name": f"j{i}"} for i in range(100)]
        calls = self.serve({"jobs": page}, {"jobs": page[:3]})
        self.assertEqual(len(ci_budget.fetch_jobs("o/r", "7", "2")), 103)
        self.assertIn("/runs/7/attempts/2/jobs?per_page=100&page=1", calls[0])
        self.assertIn("page=2", calls[1])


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


class OrgLinks(unittest.TestCase):
    """Links into other ROMA repos point to files and headings that exist."""

    BASE = "https://github.com/ROMAGroup"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.org = Path(tmp.name)
        for path, text in {
            "About/AGENTS.md": "# ROMA\n## Hard rules\n## Notes\n## Notes\n## `code` & more\n"
                               "## See [the map](map.md#x) here ##\n## `__init__`\n```\n# Fenced\n```\n",
            "About/docs/a b.md": "",
            "About/docs/x.rs": "",
            "Mine/old.md": "",
            "outside.md": "",
        }.items():
            (self.org / path).parent.mkdir(parents=True, exist_ok=True)
            (self.org / path).write_text(text)
        # The pull request's copy of Mine, beside main's: CI has both.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.mine = Path(tmp.name) / "repo"
        self.mine.mkdir()
        (self.mine / "new.md").write_text("")

    def check(self, text):
        (self.mine / "README.md").write_text(text)
        repos = repo_standard.org_repos(self.org, self.mine, "Mine")
        return repo_standard.org_link_errors(self.mine, repos)

    def test_good_links_in_every_form(self):
        for link in (
            f"[a]({self.BASE}/About/blob/main/AGENTS.md)",
            f"[a]({self.BASE}/About/blob/main/AGENTS.md#hard-rules)",
            f"[a]({self.BASE}/About/blob/main/AGENTS.md#Notes-1)",
            f"[a]({self.BASE}/About/blob/main/AGENTS.md#code--more)",
            f"[a]({self.BASE}/About/blob/main/AGENTS.md?plain=1#L2-L3)",
            f"[a]({self.BASE}/About/blob/main/AGENTS.md#see-the-map-here)",
            f"[a]({self.BASE}/About/blob/main/AGENTS.md?plain=1#L3C1-L4C2)",
            f"read {self.BASE}/About/blob/main/AGENTS.md.",
            f"{self.BASE}/About/blob/main/AGENTS.md, and {self.BASE}/About/blob/main/AGENTS.md#hard-rules.",
            f"|{self.BASE}/About/blob/main/AGENTS.md|",
            f"`{self.BASE}/About/blob/main/AGENTS.md`, '{self.BASE}/About/blob/main/AGENTS.md'",
            f"[{self.BASE}/About/blob/main/AGENTS.md] {self.BASE}/About/blob/main/AGENTS.md: "
            f"{self.BASE}/About/blob/main/AGENTS.md;",
            f"{self.BASE}/About/blob/main/AGENTS.md?plain=1<br>",
            f"[a]({self.BASE}/About/blob/main/AGENTS.md#%68ard-rules)",
            f"{self.BASE}/About/blob/main/docs/x.rs#anything",
            f"{self.BASE.lower()}/About/blob/main/AGENTS.md",
            f"<{self.BASE}/About/tree/main/docs>, {self.BASE}/about/tree/main",
            f"[a]: {self.BASE}/About/blob/main/docs/a%20b.md",
            f"{self.BASE}/Mine/blob/main/new.md",
        ):
            errors, followed, skipped = self.check(link)
            self.assertEqual((errors, skipped), ([], 0), link)
            self.assertGreater(followed, 0, link)

    def test_text_around_a_bare_address_is_not_part_of_it(self):
        url = f"{self.BASE}/About/blob/main/AGENTS.md"
        for text in (f"**{url}**", f"_{url}_", f"~~{url}~~", f"see {url}!", f"{url}<br>next",
                     f"<td>{url}</td>", f"_{url}#hard-rules_"):
            self.assertEqual(self.check(text), ([], 1, 0), text)

    def test_a_link_with_brackets_is_read_exactly(self):
        # Brackets say where the address ends, so nothing is taken off it.
        url = f"{self.BASE}/About/blob/main/AGENTS.md"
        for text in (f"[a]({url}#__init__)", f"<{url}#__init__>"):
            self.assertEqual(self.check(text), ([], 1, 0), text)
        for text in (f"[a]({url}_)", f"[a]({url}!)", f"[a]({url}.)", f"<{url}_>"):
            self.assertEqual(len(self.check(text)[0]), 1, text)

    def test_broken_links_in_every_form(self):
        for link in (
            f"[a]({self.BASE}/About/blob/main/AGENT.md)",
            f"[a]({self.BASE}/About/blob/main/AGENTS.md#hard-rule)",
            f"[a]({self.BASE}/About/blob/main/AGENTS.md#notes-2)",
            f"[a]({self.BASE}/About/blob/main/AGENTS.md#fenced)",
            f"[a]({self.BASE}/About/blob/main/AGENTS.md?plain=1#nope)",
            f"**{self.BASE}/About/blob/main/AGENT.md**",
            f"[a]({self.BASE}/About/blob/main/AGENT.md?plain=1)",
            f"read {self.BASE}/About/blob/main/AGENT.md.",
            f"<{self.BASE}/About/tree/main/doc>",
            f"[a]: {self.BASE}/about/blob/main/AGENT.md",
            f"{self.BASE}/About/blob/main/../outside.md",
        ):
            errors, _, _ = self.check(link)
            self.assertEqual(len(errors), 1, link)
            self.assertIn("README.md: link to", errors[0])

    def test_what_is_not_followed(self):
        # No checkout: counted, not failed. Fenced code, another org, a pull
        # request and another branch are not links to a file on main.
        self.assertEqual(self.check(f"{self.BASE}/Gone/blob/main/x.md"), ([], 0, 1))
        for text in (
            f"```\n{self.BASE}/About/blob/main/x.md\n```\n",
            "https://github.com/Other/About/blob/main/x.md",
            f"{self.BASE}/About/pull/1 {self.BASE}/About/blob/v1/x.md {self.BASE}/About/blob/mainline/x.md",
        ):
            self.assertEqual(self.check(text), ([], 0, 0), text)

    def test_the_command_fails_on_a_broken_link(self):
        text = f"{self.BASE}/About/blob/main/AGENT.md {self.BASE}/DevelopmentHandbook/blob/main/nope.md {self.BASE}/Mine/blob/main/new.md"
        (self.mine / "README.md").write_text(text)
        tool = Path(repo_standard.__file__)
        env = {**os.environ, "GITHUB_REPOSITORY": "ROMAGroup/Mine"}
        run = subprocess.run(
            [sys.executable, str(tool), str(self.mine), "--org", str(self.org)],
            text=True, capture_output=True, env=env,
        )
        self.assertEqual(run.returncode, 1)
        self.assertIn("link to About AGENT.md: no such file", run.stdout)
        self.assertIn("link to DevelopmentHandbook nope.md: no such file", run.stdout)
        self.assertNotIn("new.md", run.stdout)
        run = subprocess.run(
            [sys.executable, str(tool), str(self.mine), "--org", str(self.org / "nope")],
            text=True, capture_output=True, env=env,
        )
        self.assertEqual(run.returncode, 2)
        self.assertIn("no such folder", run.stderr)


class BudgetJobRequired(unittest.TestCase):
    PR_JOBS = "on:\n  pull_request:\njobs:\n  check:\n    runs-on: ubuntu-latest\n"
    BUDGET = "  budget:\n    uses: ROMAGroup/DevelopmentHandbook/.github/workflows/ci-budget.yml@main\n"

    def problems(self, text):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / ".github" / "workflows"
            folder.mkdir(parents=True)
            (folder / "ci.yml").write_text(text, encoding="utf-8")
            return repo_standard.budget_errors(Path(d))

    def test_pull_request_jobs_without_the_budget_job_fail(self):
        self.assertEqual(len(self.problems(self.PR_JOBS)), 1)

    def test_pull_request_jobs_with_the_budget_job_pass(self):
        self.assertEqual(self.problems(self.PR_JOBS + self.BUDGET), [])

    def test_workflows_that_only_call_shared_jobs_pass(self):
        text = "on:\n  pull_request:\njobs:\n  repo-standard:\n    uses: a/b/.github/workflows/repo-standard.yml@main\n"
        self.assertEqual(self.problems(text), [])

    def test_after_merge_workflows_pass(self):
        text = "on:\n  push:\n    tags: ['v*']\njobs:\n  build:\n    runs-on: ubuntu-latest\n"
        self.assertEqual(self.problems(text), [])

    def test_inline_pull_request_triggers_need_the_budget_job(self):
        jobs = "jobs:\n  check:\n    runs-on: ubuntu-latest\n"
        for on in ("on: [push, pull_request]\n", "on: pull_request\n", "on:\n  - pull_request\n"):
            with self.subTest(on=on):
                self.assertEqual(len(self.problems(on + jobs)), 1)
                self.assertEqual(self.problems(on + jobs + self.BUDGET), [])

    def test_a_comment_naming_the_budget_job_is_not_the_job(self):
        text = self.PR_JOBS + "# TODO: add ROMAGroup/DevelopmentHandbook/.github/workflows/ci-budget.yml\n"
        self.assertEqual(len(self.problems(text)), 1)

    def test_no_workflows_folder_passes(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(repo_standard.budget_errors(Path(d)), [])


class ReviewGateRequired(unittest.TestCase):
    def problems(self, files):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / ".github" / "workflows"
            folder.mkdir(parents=True)
            for name, text in files.items():
                (folder / name).write_text(text, encoding="utf-8")
            return repo_standard.gate_errors(Path(d))

    def test_missing_gate_fails(self):
        self.assertEqual(len(self.problems({"ci.yml": "on: push\n"})), 1)

    def test_gate_from_handbook_or_local_passes(self):
        for uses in ("ROMAGroup/DevelopmentHandbook/.github/workflows/review-gate.yml@main",
                     "./.github/workflows/review-gate.yml"):
            with self.subTest(uses=uses):
                self.assertEqual(self.problems({"g.yml": f"jobs:\n  gate:\n    uses: {uses}\n"}), [])

    def test_a_comment_is_not_the_gate(self):
        self.assertEqual(len(self.problems({"g.yml": "# uses: a/review-gate.yml\n"})), 1)


if __name__ == "__main__":
    unittest.main()


class NoPeople(unittest.TestCase):
    def test_a_role_passes(self):
        self.assertEqual(check.people_named("Ask the studio lead; test locally."), [])

    def test_a_team_member_fails_in_any_case(self):
        name = check.PEOPLE[0]
        self.assertEqual(check.people_named(f"Run it on {name}'s PC."), [name])
        self.assertEqual(check.people_named(f"TODO({name.lower()})"), [name])

    def test_only_whole_words_count(self):
        name = check.PEOPLE[0]
        self.assertEqual(check.people_named(f"x{name}y"), [])

    def test_each_standing_process_keeps_its_table_row(self):
        """Deleting the model-upgrade row went unnoticed: the ask list links it too."""
        text = (check.ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for rel in ("improvement/directive.md", "improvement/model-upgrade.md"):
            gone = "\n".join(line for line in text.splitlines()
                             if not (line.startswith("|") and f"]({rel}" in line))
            self.assertNotEqual(gone, text.rstrip("\n"))
            errors = []
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / "AGENTS.md").write_text(gone, encoding="utf-8")
                with mock.patch.object(check, "ROOT", Path(d)):
                    check.check_reachable(errors)
            self.assertEqual(errors, [f"AGENTS.md: no row of the table links {rel}"])

    def test_the_handbook_names_no_one(self):
        errors = []
        check.check_no_people(errors)
        self.assertEqual(errors, [])


class HumansApart(unittest.TestCase):
    def test_a_link_into_humans_is_found(self):
        md = check.ROOT / "standards" / "x.md"
        self.assertEqual(check.links_into_humans(md, "[a](../humans/first-day.md)"),
                         ["../humans/first-day.md"])
        self.assertEqual(check.links_into_humans(check.ROOT / "AGENTS.md", "[h](humans/)"),
                         ["humans/"])

    def test_other_links_and_backticked_paths_pass(self):
        md = check.ROOT / "AGENTS.md"
        text = "See `humans/`. [s](standards/git.md) [w](https://x.example/humans/a.md)"
        self.assertEqual(check.links_into_humans(md, text), [])

    def test_the_handbook_keeps_humans_apart(self):
        errors = []
        check.check_humans_apart(errors)
        self.assertEqual(errors, [])


class RepoNoPeople(unittest.TestCase):
    def write(self, root, rel, text):
        path = Path(root) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_a_name_in_a_doc_fails_and_the_roster_is_allowed(self):
        name = repo_standard.PEOPLE[0]
        with tempfile.TemporaryDirectory() as d:
            self.write(d, "team.md", f"| {name} | Founder |")
            self.write(d, "docs/x.md", f"Ask {name}.")
            self.write(d, "docs/y.md", "Ask the studio lead.")
            self.write(d, "node_modules/z.md", f"{name}")
            errors = repo_standard.people_errors(Path(d))
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("docs/x.md: names"))

    def test_a_github_handle_names_the_person(self):
        name = repo_standard.PEOPLE[0]
        for text in (f"Ask @{name}Dharanipathy.", f"1+{name}Example@users.noreply.github.com"):
            with self.subTest(text=text):
                self.assertEqual(repo_standard.people_named(text), [name])
                self.assertEqual(check.people_named(text), [name])
        self.assertEqual(repo_standard.people_named(f"{name.lower()}am"), [])

    def test_a_roster_below_the_root_is_not_allowed(self):
        name = repo_standard.PEOPLE[0]
        with tempfile.TemporaryDirectory() as d:
            self.write(d, "docs/team.md", name)
            self.assertEqual(len(repo_standard.people_errors(Path(d))), 1)
