"""False records, and whether tools/review_record.py sees it.

GitHub is a table of answers, in the form its API has."""

import base64
import contextlib
import copy
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import review_record as r  # noqa: E402

HEAD, OLD, ELSEWHERE = "a" * 40, "b" * 40, "c" * 40
LOG = ("2026-12-25T23:42:50.6Z test result: ok. 383 passed; 0 failed; 1 ignored; 0 measured\n"
       "2026-12-25T23:42:51.6Z test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured\n")
CODE = "fn a() {}\nfn b() {}\nfn guarded() -> bool {\n    true\n}\n" + "//\n" * 20


def file(text):
    return {"type": "file", "encoding": "base64", "content": base64.b64encode(text.encode()).decode()}


def run(sha, conclusion="success"):
    return {"head_sha": sha, "conclusion": conclusion, "status": "completed"}


GITHUB = {
    "repos/o/x/pulls/7": {"head": {"sha": HEAD}},
    "repos/o/x/pulls/7/commits": [{"sha": OLD}, {"sha": HEAD}],
    "repos/o/x/actions/runs/51000000001": run(HEAD),
    "repos/o/x/actions/runs/51000000002": run(OLD),
    "repos/o/x/actions/runs/51000000003": run(HEAD, "failure"),
    "repos/o/x/actions/runs/51000000001/jobs": {"jobs": [{"id": 1, "name": "test", "conclusion": "success"},
                                                        {"id": 2, "name": "lint", "conclusion": "success"},
                                                        {"id": 3, "name": "off", "conclusion": "skipped"}]},
    "repos/o/x/actions/jobs/1/logs": LOG,
    "repos/o/x/actions/jobs/2/logs": "fine",
    f"repos/o/x/contents/src/a.rs?ref={HEAD}": file(CODE),
    f"repos/o/x/contents/src?ref={HEAD}": [{"name": "a.rs"}],
}
TRUE = {
    "schema": "roma.review-approval/1", "repo": "o/x", "pr": 7, "head_sha": HEAD, "reviewer": "session_1",
    "reviewed_at": "2026-12-29T10:00:00Z", "result": "pass",
    "notes": "388 tests pass in run 51000000001, and 12 tests pass here. See src/a.rs:3.",
    "evidence": {
        "runs": [{"id": 51000000001, "conclusion": "success", "head_sha": HEAD, "tests": {"test": [388, 0]}}],
        "commands": [{"run": "cargo test", "head_sha": HEAD, "exit": 0, "tests": [12, 0],
                      "said": "test result: ok. 12 passed; 0 failed"}],
        "refs": [{"at": "src/a.rs:3", "says": "fn guarded() -> bool"}],
        "findings": [{"blocks": False, "what": "b has no test", "at": "src/a.rs:2", "says": "fn b()",
                      "shown_by": "cargo test"}],
        "not_checked": ["macOS (paused)"],
    },
}


def fake(answers=None, down=False):
    table = GITHUB | (answers or {})

    def gh(path, raw=False):
        if down:
            raise r.Unreadable(path)
        return table.get(path.split("?per_page=")[0].split("&per_page=")[0])
    return mock.patch.object(r, "gh", gh)


class Asking(unittest.TestCase):
    def ask(self, raw, *answers):
        """(what `gh` gives back, the arguments of each call)."""
        done = [subprocess.CompletedProcess([], code, out, err) for code, out, err in answers]
        with mock.patch.object(r.subprocess, "run", side_effect=done) as run:
            try:
                got = r.gh("some/logs", raw=raw)
            except r.Unreadable as e:
                got = e
        return got, [c.args[0][2:] for c in run.call_args_list]

    def test_a_log_with_colours_is_read_by_a_newer_gh_too(self):
        no = (1, b"", b"the response contains terminal escape sequences; pass --allow-escape-sequences to output it anyway")
        log = b"\x1b[32mtest result: ok. 7 passed; 0 failed\x1b[0m"
        got, calls = self.ask(True, no, (0, log, b""))
        self.assertEqual((r.counts(got), calls), ([7, 0], [["some/logs"], ["--allow-escape-sequences", "some/logs"]]))
        # An older one doesn't know the flag, so it isn't asked with it.
        self.assertEqual(self.ask(True, (1, b"", b"HTTP 502"), (0, log, b""))[1], [["some/logs"]] * 2)
        got, calls = self.ask(False, no, no, no)
        self.assertIsInstance(got, r.Unreadable)
        self.assertEqual(calls, [["some/logs"]] * 3)


class FalseRecords(unittest.TestCase):
    def wrong(self, change, answers=None):
        """The problems found once `change` made the true record false."""
        rec = copy.deepcopy(TRUE)
        change(rec, rec["evidence"])
        with fake(answers):
            return r.problems(rec)

    def refused(self, change, *words):
        errs = self.wrong(change)
        self.assertEqual(len(errs), 1, errs)
        for w in words:
            self.assertIn(w, errs[0])

    def test_a_true_record_holds(self):
        self.assertEqual(self.wrong(lambda rec, e: None), [])

    def test_a_head_that_is_not_the_prs(self):
        def change(rec, e):
            rec["head_sha"] = ELSEWHERE
            for x in (*e["runs"], *e["commands"]):
                x["head_sha"] = ELSEWHERE
        self.refused(change, "head_sha ccccccccc is no commit of o/x#7")

    def test_a_pr_that_does_not_exist(self):
        self.refused(lambda rec, e: rec.update(pr=8), "no pull request 8")

    def test_a_run_nobody_can_find(self):
        def change(rec, e):
            e["runs"].append({"id": 59999999999, "conclusion": "success", "head_sha": HEAD, "tests": {}})
        self.refused(change, "run 59999999999 doesn't exist in o/x")

    def test_a_failed_run_called_green(self):
        def change(rec, e):
            e["runs"].append({"id": 51000000003, "conclusion": "success", "head_sha": HEAD, "tests": {}})
        self.refused(change, "ended failure, not success")

    def test_a_run_that_has_not_ended_called_green(self):
        now = {"repos/o/x/actions/runs/51000000001": {"head_sha": HEAD, "conclusion": None, "status": "in_progress"}}
        self.assertIn("run 51000000001 ended in_progress, not success", self.wrong(lambda rec, e: None, now))

    def test_a_run_on_another_commit(self):
        def said_to_be_on_the_head(rec, e):
            e["runs"].append({"id": 51000000002, "conclusion": "success", "head_sha": HEAD, "tests": {}})
        self.refused(said_to_be_on_the_head, "ran on bbbbbbbbb, not on aaaaaaaaa")

        def admitted(rec, e, **more):
            e["runs"].append({"id": 51000000002, "conclusion": "success", "head_sha": OLD, "tests": {}} | more)
        self.refused(admitted, "not on the head: say `why`")
        self.refused(lambda rec, e: admitted(rec, e, why=" "), "not on the head: say `why`")
        self.assertEqual(self.wrong(lambda rec, e: admitted(rec, e, why="only main came in since")), [])

    def test_counts_that_the_log_does_not_have(self):
        for said in ({"test": [389, 0]}, {"test": [388, 1]}, {"lint": [388, 0]}, {"none": [388, 0]}):
            errs = self.wrong(lambda rec, e: e["runs"][0].update(tests=said))
            self.assertTrue(any("its log says" in x for x in errs), (said, errs))

    def test_a_command_whose_counts_are_made_up(self):
        def change(rec, e):
            e["commands"][0]["tests"] = [120, 0]
            rec["notes"] = ""
        self.refused(change, "says [120, 0] tests, but `said` shows [12, 0]")

    def test_a_command_on_another_commit(self):
        self.refused(lambda rec, e: e["commands"][0].update(head_sha=OLD), "commands[0]: ran on bbbbbbbbb")
        self.assertEqual(self.wrong(lambda rec, e: e["commands"][0].update(head_sha=OLD, why="same files")), [])

    def test_places_that_are_not_there(self):
        for kind in ("refs", "findings"):
            for at, says, words in (("src/b.rs:3", "fn", "src/b.rs doesn't exist"), ("src/a.rs:26", "//", "has 25 lines, not 26"),
                                    ("src/a.rs:0", "fn", "not 0"), ("src:1", "a.rs", "src doesn't exist"),
                                    ("src/a.rs", "fn", "not a path and a line"), ("src/a.rs:3", "", "is empty"),
                                    ("src/a.rs:3", "fn unguarded()", "doesn't say 'fn unguarded()'"),
                                    ("src/a.rs:12", "fn guarded()", "doesn't say"),
                                    ("src/a.rs:1", "//", "doesn't say")):
                with self.subTest(kind=kind, at=at, says=says):
                    self.refused(lambda rec, e: e[kind][0].update(at=at, says=says), f"{kind}[0]: ", words)
        # A quote a few lines off is still found.
        self.assertEqual(self.wrong(lambda rec, e: e["refs"][0].update(at="src/a.rs:6")), [])

    def test_a_finding_that_nothing_shows(self):
        for by in ("I read the code", "", 51000000002):
            self.refused(lambda rec, e: e["findings"][0].update(shown_by=by), "findings[0]: `shown_by`")
        self.assertEqual(self.wrong(lambda rec, e: e["findings"][0].update(shown_by=51000000001)), [])
        self.refused(lambda rec, e: e["findings"][0].update(what=" "), "`what` is empty")

    def test_a_verdict_that_its_findings_contradict(self):
        self.refused(lambda rec, e: e["findings"][0].update(blocks=True), "a pass with a finding that blocks: b has no test")
        self.refused(lambda rec, e: rec.update(result="changes-requested"), "no finding that blocks")

        def refusal(rec, e):
            rec["result"] = "changes-requested"
            e["findings"][0]["blocks"] = True
        self.assertEqual(self.wrong(refusal), [])

    def test_a_pass_of_which_nothing_ran_on_the_head(self):
        def nothing(rec, e, **command):
            e["runs"], rec["notes"] = [], ""
            e["commands"][0].update(command)
        self.assertEqual(self.wrong(nothing), [])  # the command alone is enough
        for command in ({"exit": 1}, {"changed": ["src/a.rs"]}, {"head_sha": OLD, "why": "older"}):
            self.refused(lambda rec, e: nothing(rec, e, **command), "nothing in the evidence ran on the head")

        def failed_run(rec, e):
            nothing(rec, e, exit=1)
            e["runs"] = [{"id": 51000000003, "conclusion": "failure", "head_sha": HEAD, "tests": {}}]
        self.refused(failed_run, "nothing in the evidence ran on the head")

    def test_notes_that_say_more_than_the_evidence(self):
        for more, words in ((" 545 app tests pass.", '"545 app tests", but no run or command'),
                            (" All 1,213 passed.", "counted 1213"),
                            (" Windows run 51000000002 is green.", "run 51000000002 is not in the evidence"),
                            (" https://github.com/o/x/actions/runs/51000000009", "run 51000000009 is not"),
                            (" And src/a.rs:99 is wrong.", "has 25 lines, not 99"),
                            (" In crates/none.rs:4.", "crates/none.rs doesn't exist")):
            with self.subTest(more):
                self.refused(lambda rec, e: rec.update(notes=rec["notes"] + more), "notes: ", words)
        for more in ("Ran 999 tests, OK.", "999 unit tests, all green.", "All 999 tests are green.", "It passed 999 tests.",
                     "`cargo test`: 999 passed; 0 failed.", "On the head: 999 tests of its parts, 0 failed.", "999 of our tests pass"):
            with self.subTest(more):
                self.refused(lambda rec, e: rec.update(notes=rec["notes"] + " " + more), "notes: ", "counted 999")
        for fine in (" 7 of 8 pass.", " It adds 5 tests. CI is green.", " 2 tests, 3 lines; all passed.", " It has 2 new tests, 3 checks pass.", " The 8 s test passes."):
            self.assertEqual(self.wrong(lambda rec, e: rec.update(notes=rec["notes"] + fine)), [], fine)
        for fine in (" 383 passed", " 388 passed; 12 tests pass.", " a.rs:99", " 27 of 31 were caught."):
            errs = self.wrong(lambda rec, e: rec.update(notes=rec["notes"] + fine))
            self.assertEqual(errs, [] if "383" not in fine else errs, fine)

    def test_what_a_public_repo_must_not_get(self):
        for held, words in (("ghp_" + "a" * 36, "looks like a key"), ("-----BEGIN RSA PRIVATE KEY-----", "looks like a key"),
                            ("sc-approver-key-v1:abcdef", "looks like a key"), ('password = "correcthorsebattery"', "looks like a key"),
                            ("in /home/someone/repo/a.rs", "own path (/home/someone)"), ("C:\\Users\\someone\\x", "own path"),
                            ("/Users/someone/x", "own path"), ("in /root/x", "own path")):
            with self.subTest(held):
                errs = self.wrong(lambda rec, e: rec.update(notes=rec["notes"] + " " + held))
                self.assertEqual(len(errs), 1, errs)
                self.assertIn(words, errs[0])
                self.assertNotIn("a" * 36, errs[0])
        self.refused(lambda rec, e: e["findings"][0].update(what="see /home/someone/x"), "own path")

    def test_closed_code_is_named_and_never_quoted(self):
        with mock.patch.object(r, "CLOSED", {"o/x"}):
            self.assertEqual(len(self.wrong(lambda rec, e: None)), 2)

            def bare(rec, e):
                e["refs"][0]["says"] = e["findings"][0]["says"] = ""
            self.assertEqual(self.wrong(bare), [])
            self.refused(lambda rec, e: (bare(rec, e), e["refs"][0].update(at="src/a.rs:99")), "has 25 lines, not 99")
        self.assertIn("romagroup/sourcecontrol", r.CLOSED)

    def test_the_gates_own_run_is_no_evidence(self):
        gate = {"repos/o/x/actions/runs/51000000001": run(HEAD) | {"name": "review-gate"}}
        self.assertIn("run 51000000001 is the review gate's", self.wrong(lambda rec, e: None, gate)[0])

    def test_a_run_counts_by_job_and_as_a_whole(self):
        jobs = {"jobs": [{"id": 1, "name": "test", "conclusion": "success"}, {"id": 4, "name": "app", "conclusion": "success"}]}
        more = {"repos/o/x/actions/runs/51000000001/jobs": jobs, "repos/o/x/actions/jobs/4/logs": "7 tests passed."}

        def change(rec, e):
            e["runs"][0]["tests"]["app"] = [7, 0]
            rec["notes"] = "7 app tests pass, 395 tests pass in all."
        self.assertEqual(self.wrong(change, more), [])

    def test_what_was_not_checked_is_said(self):
        for left in (None, "macOS", [""], [1]):
            self.refused(lambda rec, e: e.update(not_checked=left), "`not_checked`")
        self.assertEqual(self.wrong(lambda rec, e: e.update(not_checked=[])), [])

    def test_the_form(self):
        self.refused(lambda rec, e: rec.pop("evidence"), "no `evidence`")
        self.refused(lambda rec, e: rec.update(evidence=[]), "not an object")
        self.refused(lambda rec, e: e.pop("runs"), "`runs` missing")
        self.refused(lambda rec, e: e.update(extra=[]), "unknown field `extra`")
        self.refused(lambda rec, e: e["runs"].append("51000000001"), "runs[1]: not an object")
        self.refused(lambda rec, e: e["runs"][0].update(id=True), "`id` missing or of the wrong kind")
        self.refused(lambda rec, e: e["runs"][0].update(conclusions="x"), "unknown field `conclusions`")
        self.refused(lambda rec, e: e["findings"][0].update(blocks="no"), "`blocks` missing")
        self.refused(lambda rec, e: e["commands"][0].update(why=1), "`why` is of the wrong kind")
        self.refused(lambda rec, e: rec.update(head_sha="a" * 12), "full commit id")

    def test_a_file_over_a_megabyte_is_read_too(self):
        big = {f"repos/o/x/contents/src/a.rs?ref={HEAD}": {"type": "file", "encoding": "none", "content": "", "sha": "s"},
               "repos/o/x/git/blobs/s": file(CODE)}
        self.assertEqual(self.wrong(lambda rec, e: None, big), [])


class Counts(unittest.TestCase):
    def test_what_test_programs_say(self):
        for text, want in ((LOG, [388, 0]), ("test result: FAILED. 3 passed; 2 failed; 0 ignored", [3, 2]),
                           ("Ran 262 tests in 44.7s\n\nOK (skipped=1)\n", [261, 0]),
                           ("2026-12-25T23:42:50.6Z Ran 5 tests in 1s\n2026-12-25T23:42:50.6Z \n"
                            "2026-12-25T23:42:50.6Z FAILED (failures=1, errors=2)", [2, 3]),
                           ("🎉 603 tests passed.", [603, 0]), ("❌ 600 tests passed, 3 failed.", [600, 3]),
                           ("      Tests  2 failed | 214 passed (216)", [214, 2]),
                           ("\x1b[2m      Tests \x1b[22m \x1b[1m\x1b[32m214 passed\x1b[39m\x1b[22m (214)", [214, 0]),
                           ("built in 3 s", None)):
            self.assertEqual(r.counts(text), want, text)


class Commands(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        env = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"} | {
            f"GIT_{who}_{what}": "t" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}
        patch = mock.patch.dict(os.environ, env)
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(os.chdir, os.getcwd())
        (self.dir / "repo").mkdir()
        os.chdir(self.dir / "repo")
        subprocess.run("git init -q -b main && echo 1 > a && git add a && git commit -qm x && git update-ref refs/base HEAD",
                       shell=True, check=True)

    def main(self, *args):
        out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with contextlib.redirect_stdout(out):
            code = r.main(list(args))
        out.flush()
        return code, out.buffer.getvalue().decode()

    def test_a_new_record_holds_what_github_knows(self):
        listing = {f"repos/o/x/actions/runs?head_sha={HEAD}": {"workflow_runs": [
            {"id": 51000000001, "name": "ci", "conclusion": "success"}, {"id": 5, "name": "review-gate", "conclusion": "success"},
            {"id": 6, "name": "slow", "conclusion": None}]}}
        with fake(listing):
            self.assertEqual(self.main("new", "--repo", "o/x", "--pr", "7", "--reviewer", "session_1", "--same-session",
                                       "--dir", str(self.dir / "not/there"))[0], 0)
        path = self.dir / "not/there" / f"o-x-7-{HEAD[:12]}-same-session.json"
        self.assertIn('"test": [388, 0]', path.read_text())
        rec = json.loads(path.read_text())
        self.assertEqual(rec["evidence"]["runs"], TRUE["evidence"]["runs"])
        with fake():
            self.assertTrue(r.problems(rec))  # no verdict yet
            self.assertEqual(r.problems(rec | {"result": "pass", "notes": "read it"}), [])

    def test_a_command_is_written_down_as_it_went(self):
        path = self.dir / "rec.json"
        path.write_text(json.dumps(TRUE))
        code, out = self.main("run", "--file", str(path), "--", sys.executable, "-c",
                              "print('test result: ok. 4 passed; 0 failed'); print('x' * 9000)")
        self.assertEqual(code, 0)
        self.assertIn("4 passed", out)
        (Path("a")).write_text("2")
        code, _ = self.main("run", "--file", str(path), "--why", "older", "--", sys.executable, "-c",
                            "import sys; print('no', file=sys.stderr); sys.exit(3)")
        self.assertEqual(code, 3)
        head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        first, second = json.loads(path.read_text())["evidence"]["commands"][1:]
        self.assertEqual((first["exit"], first["tests"], first["head_sha"], first.get("changed")), (0, [4, 0], head, None))
        self.assertEqual(r.counts(first["said"]), [4, 0])
        self.assertEqual((second["exit"], second["tests"], second["said"], second["changed"], second["why"]),
                         (3, None, "no", ["a"], "older"))

    def test_what_a_command_said_is_public(self):
        path = self.dir / "rec.json"
        path.write_text(json.dumps(TRUE))
        with mock.patch.dict(os.environ, {"MY_TOKEN": "plain words"}):
            _, out = self.main("run", "--file", str(path), "--", sys.executable, "-c",
                               "import os; print(os.getcwd()); print('key ghp_' + 'a' * 36, os.environ['MY_TOKEN'], '/home/me/x')",
                               "/home/me/arg")
        done = json.loads(path.read_text())["evidence"]["commands"][-1]
        self.assertEqual(done["said"], ".\nkey <cut> <cut> ~/x")
        self.assertTrue(done["run"].endswith("~/arg"), done["run"])
        self.assertIn("which becomes public", out)

    def test_no_part_of_a_key_becomes_public(self):
        # One that starts before the part that is kept, and one of many lines.
        path = self.dir / "rec.json"
        for shown in ("'ghp_' + 'Zq9' * 12 + ' ' + 'x' * (r.SAID - 20)",
                      "'-----BEGIN PRIVATE KEY-----\\n' + 'Zq9Zq9\\n' * 9 + '-----END PRIVATE KEY-----\\nafter'",
                      "'-----BEGIN RSA PRIVATE KEY-----\\n' + 'Zq9Zq9\\n' * 200"):
            path.write_text(json.dumps(TRUE))
            self.main("run", "--file", str(path), "--", sys.executable, "-c",
                      f"print({shown.replace('r.SAID', str(r.SAID))})")
            said = json.loads(path.read_text())["evidence"]["commands"][-1]["said"]
            self.assertNotIn("Zq9", said)
            self.assertIn("<cut>" if "x" not in shown else "xxx", said)

    @mock.patch.object(r, "now", lambda: "2026-12-27T12:00:00Z")
    def test_only_records_this_change_adds_are_checked_in_ci(self):
        folder = Path(r.review_gate.APPROVALS)
        folder.mkdir(parents=True)
        false = copy.deepcopy(TRUE)
        false["evidence"]["runs"][0]["tests"] = {"test": [9999, 0]}
        before = {k: v for k, v in TRUE.items() if k != "evidence"}

        def add(name, rec):
            (folder / name).write_text(json.dumps(rec))
            subprocess.run("git add -A && git commit -qm x", shell=True, check=True)
        add("was-there.json", false)
        subprocess.run(["git", "update-ref", "refs/base", "HEAD"], check=True)
        add("old.json", before | {"reviewed_at": "2026-12-27T23:59:59Z"})
        with fake():
            self.assertEqual(self.main("check", "--added", "refs/base")[0], 0)
            # Whoever writes one now has the tool.
            self.assertEqual(self.main("check", str(folder / "old.json"))[0], 1)
            with mock.patch.object(r, "now", lambda: "2026-12-28T00:00:00Z"):  # dated back
                self.assertEqual(self.main("check", "--added", "refs/base")[0], 1)
            add("late.json", before)
            code, out = self.main("check", "--added", "refs/base")
            self.assertEqual(code, 1)
            self.assertIn("late.json\n  - no `evidence`", out)
            subprocess.run(["git", "update-ref", "refs/base", "HEAD"], check=True)
            add("false.json", false)
            code, out = self.main("check", "--added", "refs/base")
        self.assertEqual((code, out.count("ok  "), out.count("WRONG  false.json")), (1, 0, 1), out)

    def test_no_answer_is_no_pass(self):
        path = self.dir / "rec.json"
        path.write_text(json.dumps(TRUE))
        with fake(down=True):
            code, out = self.main("check", str(path))
        self.assertEqual(code, 1)
        self.assertIn("try again", out)
        path.write_text("{")
        self.assertEqual(self.main("check", str(path))[0], 1)


class Sabotage(unittest.TestCase):
    """On a small repository of its own, with real test runs."""

    CODE = "def big(n):\n    return n > 10\n\n\ndef odd(n):\n    return n % 2 == 1\n"
    TESTS = ("import unittest\nfrom a import big\n\n\nclass T(unittest.TestCase):\n"
             "    def test_big(self):\n        self.assertTrue(big(11))\n        self.assertFalse(big(10))\n")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        (self.repo / "a.py").write_text(self.CODE)
        (self.repo / "test_a.py").write_text(self.TESTS)
        for c in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
            subprocess.run(["git", *c], cwd=self.repo, check=True)
        self.record = self.tmp / "r.json"
        self.record.write_text(json.dumps(TRUE | {"notes": "Read it.", "evidence": TRUE["evidence"] | {"commands": []}}))
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)

    def go(self, *breaks, command=(sys.executable, "-m", "unittest", "test_a"), more=()):
        plan = self.tmp / "plan.json"
        plan.write_text(json.dumps([dict(zip(("what", "file", "old", "new", "run"), b)) for b in breaks]))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = r.main(["sabotage", "--file", str(self.record), "--plan", str(plan), *more, "--", *command])
        self.out = out.getvalue()
        return code, json.loads(self.record.read_text())

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, capture_output=True, text=True, check=True).stdout

    def test_each_break_is_told_with_the_test_that_caught_it(self):
        for jobs in ("1", "3"):
            with self.subTest(jobs=jobs):
                self.setUp()
                code, rec = self.go(("the limit moves", "a.py", "n > 10", "n > 9"), ("odd is even", "a.py", "== 1", "== 0"),
                                    ("it is no Python", "a.py", "def big(n):", "def big(n"), more=("--jobs", jobs))
                self.assertEqual(code, 1)
                self.assertIn("- the limit moves -> test_big\n", rec["notes"])
                self.assertIn("- odd is even -> no test (NOT CAUGHT)", rec["notes"])
                self.assertIn("1 of 3 breaks caught", self.out)
                whole, *each = rec["evidence"]["commands"]
                self.assertEqual((whole["exit"], whole["tests"], "changed" in whole), (0, [1, 0], False))
                self.assertEqual([c["changed"] for c in each], [["a.py"]] * 4)
                # The one that was caught, twice.
                self.assertEqual([c["exit"] for c in each][:3], [1, 1, 0])
                self.assertIn('with the break "the limit moves", again: ', each[1]["run"])
                self.assertTrue(rec["notes"].startswith("Read it."))
                self.assertEqual(r.shape(rec["evidence"]), [])
                # The checkout and its list of copies are as they were.
                self.assertEqual((self.git("status", "--porcelain"), self.git("worktree", "list").count("\n")), ("", 1))

    def test_a_break_is_undone_before_the_next(self):
        two = [(f"no {n}", "a.py", "n > 10", f"n > {n}") for n in (8, 9)]
        code, rec = self.go(*two, ("a word", "a.py", "def odd(n)", "def odd(m, n=0)"))
        self.assertEqual([c["exit"] for c in rec["evidence"]["commands"]], [0, 1, 1, 1, 1, 0])

    def test_a_break_that_builds_nothing_is_no_proof(self):
        self.assertEqual(r.verdict(101, None, "error: could not compile `x`")[0], "void")
        self.assertEqual(r.verdict(1, [3, 0], "")[0], "void")
        self.assertEqual(r.verdict(0, [3, 0], "")[0], "missed")
        self.assertEqual(r.verdict(1, [3, 1], ""), ("caught", "a test"))

    def test_a_command_that_proves_nothing_is_refused(self):
        one = ("the limit moves", "a.py", "n > 10", "n > 9")
        for command in ((sys.executable, "-c", "print('fine')"), (sys.executable, "-m", "unittest", "test_none")):
            with self.subTest(command), self.assertRaisesRegex(SystemExit, "breaks prove nothing"):
                self.go(one, command=command)
        self.assertEqual(json.loads(self.record.read_text())["evidence"]["commands"], [])

    def test_a_break_has_to_be_a_break(self):
        for b, why in ((("x", "a.py", "not there", ""), "0 times"), (("x", "a.py", "return", ""), "2 times"),
                       (("x", "a.py", "n > 10", "n > 10"), "differ"), (("x", "b.py", "a", "b"), "no file"),
                       (("x", str(self.record), "Read it", "b"), "no file"), ((" ", "a.py", "n > 10", "b"), "what")):
            with self.subTest(b), self.assertRaisesRegex(SystemExit, why):
                self.go(b)

    def test_a_break_that_hangs_was_noticed(self):
        code, rec = self.go(("it never ends", "a.py", "return n > 10", "while True: pass"), more=("--limit", "3"))
        self.assertEqual((code, rec["evidence"]["commands"][1]["exit"]), (0, 124))
        self.assertIn("it never ends -> no end after 3 s", rec["notes"])

    def test_a_break_can_have_a_command_of_its_own(self):
        own = f"{sys.executable} -m unittest -v test_a.T.test_big"
        code, rec = self.go(("the limit moves", "a.py", "n > 10", "n > 9", own), ("again", "a.py", "n > 10", "n > 8"))
        self.assertEqual((code, len(rec["evidence"]["commands"])), (0, 6))
        self.assertIn("test_a.T.test_big", rec["evidence"]["commands"][2]["run"])

    def test_a_break_of_the_same_length_is_no_old_file(self):
        # Python knows a compiled file by its time in seconds and its length.
        some = [(f"{i}", "a.py", "n > 10", "n > 1" + "19"[i % 2]) for i in range(4)] + [("same", "a.py", "== 1", "!= 0")] * 4
        code, rec = self.go(*some)
        self.assertEqual([c["exit"] for c in rec["evidence"]["commands"]], [0] + [1] * 8 + [0] * 4)

    def test_what_one_break_leaves_the_next_does_not_find(self):
        (self.repo / ".gitignore").write_text("kept\n")
        (self.repo / "test_a.py").write_text(self.TESTS + (
            "        import os\n        self.assertFalse(os.path.exists('kept'))\n"
            "        self.assertFalse(os.path.exists('new'))\n").replace("        import", "    def test_left(self):\n        import")
            + "    def tearDown(self):\n        if not big(11):\n            open('kept', 'w').close(); open('new', 'w').close()\n")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "y")
        code, rec = self.go(("bad", "a.py", "n > 10", "n > 99"), ("not seen", "a.py", "== 1", "!= 0"))
        self.assertIn("- not seen -> no test (NOT CAUGHT)", rec["notes"])

    def test_the_reviewers_own_build_folder_is_left_alone(self):
        (self.repo / "test_a.py").write_text(self.TESTS + "        import os\n        d = os.environ['CARGO_TARGET_DIR']\n"
                                             "        os.makedirs(d, exist_ok=True)\n        open(d + '/x', 'w').close()\n")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "y")
        for jobs in ("1", "2"):
            own = self.tmp / f"target{jobs}"
            with mock.patch.dict(os.environ, {"CARGO_TARGET_DIR": str(own)}):
                self.go(("a", "a.py", "n > 10", "n > 9"), ("b", "a.py", "n > 10", "n > 8"), more=("--jobs", jobs))
            self.assertEqual(sorted(p.name for p in own.iterdir()), ["sabotage-0", "sabotage-1"][:int(jobs)])

    def test_tests_that_get_in_each_others_way_are_not_run_at_once(self):
        lock = self.tmp / "lock"
        (self.repo / "test_a.py").write_text(self.TESTS + (
            f"        import os, time\n        os.mkdir({str(lock)!r})\n        time.sleep(1)\n        os.rmdir({str(lock)!r})\n"))
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "y")
        two = ("a", "a.py", "n > 10", "n > 9"), ("b", "a.py", "== 1", "!= 0")
        with self.assertRaisesRegex(SystemExit, "2 times at once, so breaks prove nothing"):
            self.go(*two, more=("--jobs", "2"))

    def test_a_module_that_cannot_be_read_was_judged_by_no_test(self):
        code, rec = self.go(("no Python", "a.py", "def big(n):", "def big(n"), command=(sys.executable, "-m", "unittest", "discover"))
        self.assertIn("no Python -> it broke the build", rec["notes"])
        self.assertEqual(code, 1)
        # Beside a test that did fail it is no matter.
        self.assertEqual(r.verdict(1, [0, 2], "ERROR: m (unittest.loader._FailedTest.m)\nFAIL: test_b (n.T.test_b)\n")[0], "caught")

    def test_a_pipe_hides_no_broken_build(self):
        code, rec = self.go(("no Python", "a.py", "def big(n):", "def big(n"),
                            command=("sh", "-c", f"{sys.executable} -m unittest test_a 2>&1 | cat"))
        self.assertIn("no Python -> it broke the build", rec["notes"])
        self.assertEqual((r.verdict(0, None, "")[0], r.verdict(0, [0, 0], "")[0]), ("void", "void"))

    def test_a_failed_test_before_a_pipe_counts(self):
        self.assertEqual(r.verdict(0, [3, 1], "FAIL: test_b (n.T.test_b)\n"), ("caught", "test_b"))

    def test_in_a_folder_of_the_repo(self):
        (self.repo / "in").mkdir()
        for f in ("a.py", "test_a.py"):
            self.git("mv", f, f"in/{f}")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "y")
        os.chdir(self.repo / "in")
        self.assertEqual(self.go(("the limit moves", "in/a.py", "n > 10", "n > 9"))[0], 0)

    def test_stopped_it_leaves_nothing_and_records_nothing(self):
        # A folder that is away for now is another's worktree all the same.
        self.git("worktree", "add", "-q", "--detach", str(self.tmp / "other"))
        (self.tmp / "other").rename(self.tmp / "away")
        (self.repo / "test_a.py").write_text(self.TESTS + """        if not big(12):
            import os, subprocess, sys, time
            # One with a session of its own, that `ps` shows as this run's.
            subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)", os.environ["TMPDIR"]],
                             start_new_session=sys.platform == "linux")
            time.sleep(600)
""")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "y")
        plan = self.tmp / "p.json"
        was = self.record.read_text()
        # A git that is slow with worktrees, and says when it begins.
        git, says = self.tmp / "bin" / "git", self.tmp / "says"
        git.parent.mkdir()
        git.write_text(f'#!/bin/sh\n[ "$1" != worktree ] || {{ echo "$2" >> "{says}"; sleep 0.2; }}\n'
                       f'exec "{shutil.which("git")}" "$@"\n')
        git.chmod(0o755)
        path = f"{git.parent}{os.pathsep}{os.environ['PATH']}"
        for number, when, breaks in ((signal.SIGINT, "add", 9), (signal.SIGTERM, "in a test", 9),
                                     (signal.SIGINT, "in a test", 9), (signal.SIGINT, "remove", 1)):
            with self.subTest(number=number, when=when), tempfile.TemporaryDirectory() as tmp:
                says.write_text("")
                plan.write_text(json.dumps([{"what": str(i), "file": "a.py", "old": "n > 10",
                                             "new": "n in (11,)" if breaks > 1 else "n > 9"} for i in range(breaks)]))
                p = subprocess.Popen([sys.executable, r.__file__, "sabotage", "--file", str(self.record), "--plan", str(plan),
                                      "--jobs", "2", "--", *(("sleep", "25") if when == "add" else
                                                             (sys.executable, "-m", "unittest", "test_a"))],
                                     env=dict(os.environ, TMPDIR=tmp, PATH=path), stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, start_new_session=True)
                if when == "in a test":
                    for _ in range(2):
                        self.assertIn("unbroken", p.stdout.readline())
                    time.sleep(1)
                began = time.monotonic()
                while when not in says.read_text() + "in a test" and time.monotonic() - began < 30:
                    time.sleep(0.01)
                began = time.monotonic()
                while p.poll() is None and time.monotonic() - began < 30:
                    # As a terminal does, to all it runs in this session: again and
                    # again, also while it cleans up. Once, where the tests are to begin yet.
                    with contextlib.suppress(ProcessLookupError):
                        os.killpg(p.pid, number)
                    if when == "add":
                        break
                    time.sleep(0.002)
                out, err = p.communicate(timeout=60)
                self.assertIn("nothing was added", err)
                self.assertNotIn("void", out)  # what a test says when it is ended
                self.assertLess(time.monotonic() - began, 20)
                self.assertNotEqual(p.returncode, 0)
                self.assertEqual((os.listdir(tmp), self.record.read_text()), ([], was))
                self.assertEqual(self.git("worktree", "list").count("\n"), 2)
                self.assertNotIn(tmp, subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout)

    @unittest.skipUnless(sys.platform == "linux", "elsewhere only its process group is ended")
    def test_what_a_break_leaves_running_is_blamed_on_no_other(self):
        # The program it leaves has a session of its own and outlives its parent.
        mark = f"left-by-{self.tmp.name}"
        (self.repo / "test_a.py").write_text(self.TESTS + f"""
    def test_nothing_runs(self):
        import subprocess
        self.assertNotIn("{mark}", subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout)
""")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "y")
        leaves = (f'__import__("subprocess").Popen(["sh", "-c", "setsid sh -c \'sleep 600; : {mark}\' &"]).wait() or n % 2 == 1')
        code, rec = self.go(("it leaves a program", "a.py", "    return n > 10", f"    odd = lambda n: {leaves}\n    odd(n)\n    return n > 9"),
                            ("nobody asks about odd", "a.py", "== 1", "== 0"))
        self.assertEqual(code, 1)
        self.assertIn("- it leaves a program -> test_big", rec["notes"])
        self.assertIn("- nobody asks about odd -> no test (NOT CAUGHT)", rec["notes"])
        self.assertNotIn(mark, subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout)

    def test_a_break_that_is_caught_only_once_is_not_caught(self):
        # Run 1 is the unbroken one. A test fails in run 2 for no break's sake; in run 3 none, another or the same.
        for fails, other, name, both in (("n == 2", "n == 9", "other", False), ("n == 2", "n == 3", "other", False),
                                         ("n == 2", "n == 3", "chance", False), ("n in (2, 3)", "n == 9", "other", True)):
            with self.subTest(fails=fails, other=other, name=name):
                self.setUp()
                count = self.tmp / "count"
                (self.repo / "test_a.py").write_text(self.TESTS + f"""
    def test_chance(self):
        with open({str(count)!r}, "a+") as f:
            f.write("x")
            n = f.tell()
        self.assertFalse({fails})


class U(unittest.TestCase):
    def test_{name}(self):
        n = len(open({str(count)!r}).read())
        self.assertFalse({other})
""")
                self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "y")
                code, rec = self.go(("nobody asks about odd", "a.py", "== 1", "== 0"))
                self.assertEqual(code, 0 if both else 1)
                self.assertIn("odd -> " + ("test_chance" if both else "test_chance failed once and not again (NOT CAUGHT)"),
                              rec["notes"])

    def test_what_can_not_be_ended_ends_it(self):
        was = self.record.read_text()
        # (As if the 20 seconds were over: whatever is left then is there still.)
        with mock.patch.object(r, "KEEPER", r.KEEPER.replace("+ 20", "- 1")), \
                self.assertRaisesRegex(SystemExit, "can't be ended"):
            self.go(("the limit moves", "a.py", "n > 10", "n > 9"),
                    command=("sh", "-c", f"setsid sleep 5 & {sys.executable} -m unittest test_a"))
        self.assertEqual(self.record.read_text(), was)

    def test_a_module_that_is_not_imported_is_no_second_failure(self):
        # The same two, and one test program that the break keeps from being read.
        count = self.tmp / "count"
        (self.repo / "test_b.py").write_text("from a import odd\nfrom test_a import T\n")
        (self.repo / "test_a.py").write_text(f"""import unittest

class T(unittest.TestCase):
    def test_chance(self):
        with open({str(count)!r}, "a+") as f:
            f.write("x")
            n = f.tell()
        self.assertNotEqual(n, 3)

    def test_other(self):
        self.assertNotEqual(len(open({str(count)!r}).read()), 4)
""")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "y")
        code, rec = self.go(("no odd", "a.py", "def odd(n)", "def odt(n)"), command=(sys.executable, "-m", "unittest", "test_a", "test_b"))
        self.assertIn("- no odd -> test_b failed once and not again (NOT CAUGHT)", rec["notes"].replace("test_chance, ", "").replace(", test_chance", ""))

    def kept(self, *command):
        return subprocess.run([sys.executable, "-I", "-c", r.KEEPER, *command], timeout=60, capture_output=True, text=True)

    @unittest.skipUnless(sys.platform == "linux", "elsewhere only its process group is ended")
    def test_the_command_can_do_nothing_to_its_keeper(self):
        for command, code in (("exit 251", 251), ("kill -9 $$", 137), ("kill -9 0", 137), ("sleep 60 & exit 3", 3),
                              ("trap 'trap \"\" TERM; kill 0' EXIT; sleep 60 & exit 0", 0)):
            with self.subTest(command):
                self.assertEqual(self.kept("sh", "-c", command).returncode, code)
        # What outlived its parent is let go once it has ended.
        gone = "p=$(sh -c 'sleep 60 >/dev/null & echo $!'); kill -9 $p; for i in $(seq 500); do kill -0 $p || exit 0; sleep 0.01; done; exit 1"
        self.assertEqual(self.kept("sh", "-c", gone).returncode, 0)

    @unittest.skipUnless(sys.platform == "linux", "elsewhere only its process group is ended")
    def test_a_stop_after_the_command_has_ended_changes_nothing(self):
        # Told to stop just before and just after it stops listening.
        ignored = "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
        self.assertEqual(r.KEEPER.count(ignored), 1)
        stop = "os.kill(os.getpid(), signal.SIGTERM)\n"
        with mock.patch.object(r, "KEEPER", r.KEEPER.replace(ignored, stop + ignored + stop)):
            done = self.kept("sh", "-c", f"setsid sh -c 'sleep 60; : {self.tmp.name}' & exit 3")
        self.assertEqual((done.returncode, done.stderr), (3, ""))
        self.assertNotIn(self.tmp.name, subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout)

    @unittest.skipUnless(sys.platform == "linux", "elsewhere only its process group is ended")
    def test_one_that_the_list_misses_is_ended_all_the_same(self):
        # As when it forks while the list is made.
        blind = "def below(n=[]):\n    n.append(1)\n    if len(n) < 3:\n        return []\n"
        with mock.patch.object(r, "KEEPER", r.KEEPER.replace("def below():\n", blind)):
            self.kept("sh", "-c", f"setsid sh -c 'sleep 60; : {self.tmp.name}' &")
        self.assertNotIn(self.tmp.name, subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout)

    @unittest.skipUnless(sys.platform == "linux", "elsewhere only its process group is ended")
    def test_a_command_that_stops_its_own_group_has_an_end(self):
        code, rec = self.go(("it stops", "a.py", "    return n > 10", "    __import__('os').kill(0, 19)"), more=("--limit", "2"))
        self.assertIn("- it stops -> no end after 2 s", rec["notes"])

    def test_a_copy_that_git_can_not_put_back_ends_it(self):
        # It would keep the last break, which the next one would be blamed for.
        git = self.tmp / "bin" / "git"
        git.parent.mkdir()
        git.write_text(f'#!/bin/sh\n[ "$1" != reset ] || {{ echo "no reset today" >&2; exit 3; }}\n'
                       f'exec "{shutil.which("git")}" "$@"\n')
        git.chmod(0o755)
        was = self.record.read_text()
        plan = self.tmp / "p.json"
        plan.write_text(json.dumps([{"what": "x", "file": "a.py", "old": "n > 10", "new": "n > 9"}]))
        p = subprocess.run([sys.executable, r.__file__, "sabotage", "--file", str(self.record), "--plan", str(plan),
                            "--", sys.executable, "-m", "unittest", "test_a"], capture_output=True, text=True,
                           env=dict(os.environ, PATH=f"{git.parent}{os.pathsep}{os.environ['PATH']}"))
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no reset today", p.stderr)
        self.assertNotIn("caught", p.stdout)
        self.assertEqual(self.record.read_text(), was)

    def test_no_key_or_path_becomes_public(self):
        key = "ghp_" + "a" * 36
        code, rec = self.go((f"with {key} in {Path.home()}/x", "a.py", "n > 10", "n > 9"))
        text = json.dumps(rec)
        self.assertNotIn(key, text)
        self.assertNotIn(str(self.tmp), text)
        self.assertEqual(r.not_for_everyone(rec), [])

    def test_the_names_of_tests_that_failed(self):
        self.assertEqual(r.verdict(1, [0, 5], "".join(f"FAIL: test_{i} (m.T)\n" for i in range(5)))[1], "test_0, test_1, test_2 and 2 more")
        self.assertEqual(r.failing(
            "test a::b ... ok\ntest a::c ... FAILED\ntest crates/x/tests/y.rs z::d ... FAILED (0.1s): exit\n"
            "test e - should panic ... FAILED\nFAIL: test_f (m.T.test_f)\nERROR: test_g (m.T.test_g) (n=1)\n"
            " FAIL  src/a.test.ts > adds > one\n00:03 +1 -1: the screen shows it [E]\n"),
            ["a::c", "z::d", "e", "test_f", "test_g", "src/a.test.ts > adds > one", "the screen shows it"])
        self.assertEqual(r.failing(
            "failures:\n\n---- t::a stdout ----\ntest other ... FAILED\n\nfailures:\n    t::a\n    t::b\n\n"
            "test result: FAILED. 1 passed; 2 failed; 0 ignored\n"), ["t::a", "t::b"])

    def test_the_same_test_is_one_of_the_same_place(self):
        def cargo(name, program, quiet=False):
            before = "" if quiet else f"     Running tests/{program}.rs (target/debug/deps/{program}-0123)\n"
            return (f"{before}\nfailures:\n\n---- {name} stdout ----\nFAIL: test_x (t.T.test_x)\n\nfailures:\n    {name}\n\n"
                    f"test result: FAILED. 1 passed; 1 failed; 0 ignored\n\n"
                    f"error: test failed, to rerun pass `--test {program}`\n")
        good = "     Running tests/z.rs (target/debug/deps/z-0123)\ntest result: ok. 3 passed; 0 failed\n"
        for quiet in (False, True):
            with self.subTest(quiet=quiet):
                a = r.exactly(cargo("works", "a", quiet))
                self.assertEqual((a, a & r.exactly(cargo("works", "b", quiet))), ({"works (--test a)"}, set()))
                self.assertFalse(a & r.exactly(cargo("other", "a", quiet)))
                self.assertEqual(r.exactly(good + cargo("works", "a", quiet) + good + cargo("works", "b", quiet)),
                                 {"works (--test a)", "works (--test b)"})
        # Its own word for the program where the last line is missing.
        self.assertEqual(r.exactly(good + cargo("works", "a").split("error: test")[0]), {"works (tests/a.rs)"})
        line = "2026-01-0{}T00:00:00Z test crates/x/tests/{}.rs z::d ... FAILED"
        self.assertEqual(r.exactly(line.format(1, "y")), r.exactly(line.format(2, "y")))
        self.assertFalse(r.exactly(line.format(1, "y")) & r.exactly(line.format(1, "x")))
        self.assertEqual(r.exactly(" FAIL  src/a.test.ts > adds > one 12ms\n"), r.exactly(" FAIL  src/a.test.ts > adds > one 9ms\n"))


class Delta(unittest.TestCase):
    """What is left to read once a reviewed commit and main are left out."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.git("init", "-q", "-b", "main")
        self.commit(a="1\n2\n3\n4\n5\n6\n7\n8\n9\n", doc="one\n")
        self.git("checkout", "-qb", "pr")
        self.reviewed = self.commit(a="1\n2\n3\n4\n5\n6\n7\n8\n9 pr\n", doc="one, pr\n")
        self.git("checkout", "-q", "main")

    def git(self, *args, ok=True):
        r = subprocess.run(["git", "-C", self.dir, "-c", "user.name=t", "-c", "user.email=t@t", *args],
                           capture_output=True, text=True)
        self.assertTrue(r.returncode == 0 or not ok, r.stderr)
        return r.stdout.strip()

    def commit(self, **files):
        for name, text in files.items():
            (Path(self.dir) / name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        return self.git("rev-parse", "HEAD")

    def left(self):
        return r.beyond_main(self.dir, self.reviewed, self.git("rev-parse", "pr"), "main")

    def join(self):
        self.git("checkout", "-q", "pr")
        self.git("merge", "-q", "--no-edit", "main", ok=False)

    def test_main_alone_leaves_nothing(self):
        self.commit(a="1 main\n2\n3\n4\n5\n6\n7\n8\n9\n", b="new on main\n")
        self.join()
        self.assertEqual(self.left(), "")

    def test_later_work_is_all_that_is_shown(self):
        self.commit(b="new on main\n")
        self.join()
        self.commit(a="1\n2 later\n3\n4\n5\n6\n7\n8\n9 pr\n")
        self.assertIn("+2 later", self.left())
        self.assertNotIn("new on main", self.left())
        self.assertNotIn("9 pr\n+", self.left())

    def test_a_resolved_conflict_is_shown(self):
        self.commit(doc="one, main\n")
        self.join()
        self.commit(doc="one, pr and main\n")
        self.assertIn("+one, pr and main", self.left())
        self.assertNotIn("+9 pr", self.left())

    def test_an_edit_slipped_into_a_merge_is_shown(self):
        self.commit(b="new on main\n")
        self.git("checkout", "-q", "pr")
        self.git("merge", "-q", "--no-commit", "main")
        self.commit(c="slipped in\n")
        self.assertIn("+slipped in", self.left())

    def test_rewritten_history_is_not_guessed_at(self):
        self.git("branch", "-qf", "pr", "main")
        with self.assertRaisesRegex(SystemExit, "read the whole change"):
            self.left()


if __name__ == "__main__":
    unittest.main()
