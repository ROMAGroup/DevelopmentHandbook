import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import branch_hygiene as bh  # noqa: E402


def run(repo, *args):
    subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True)


class Classify(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.repo = self.tmp.name
        run(r, "init", "-q", "-b", "main")
        run(r, "config", "user.email", "agent@studio.example")
        run(r, "config", "user.name", "agent")
        Path(r, "a.txt").write_text("one\n")
        run(r, "add", "-A")
        run(r, "commit", "-qm", "start")

    def tearDown(self):
        self.tmp.cleanup()

    def branch(self, name, path, text):
        run(self.repo, "checkout", "-q", "-b", name, "main")
        Path(self.repo, path).parent.mkdir(parents=True, exist_ok=True)
        Path(self.repo, path).write_text(text)
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", name)
        run(self.repo, "checkout", "-q", "main")

    def two_commits(self, name):
        run(self.repo, "checkout", "-q", "-b", name, "main")
        for text in ("two\n", "three\n"):
            Path(self.repo, "a.txt").write_text(text)
            run(self.repo, "commit", "-qam", text)
        run(self.repo, "checkout", "-q", "main")

    def test_squash_merged_branch_is_in_main(self):
        self.branch("done", "b.txt", "two\n")
        run(self.repo, "merge", "-q", "--squash", "done")
        run(self.repo, "commit", "-qm", "squash")
        self.assertEqual(bh.classify(self.repo, "main", "done"), ("in-main", {}))

    def test_squash_merged_then_edited_nearby_is_still_in_main(self):
        # A conflict with main is not lost work: Rivet's squash-merged
        # branches all conflicted once main moved on.
        self.branch("done", "a.txt", "one\ntwo\n")
        run(self.repo, "merge", "-q", "--squash", "done")
        run(self.repo, "commit", "-qm", "squash")
        Path(self.repo, "a.txt").write_text("zero\none\ntwo\n")
        run(self.repo, "commit", "-qam", "later")
        self.assertEqual(bh.classify(self.repo, "main", "done"), ("in-main", {}))

    def test_stranded_tests_are_listed(self):
        self.branch("review-tests", "tests/review.rs", "fn t() {}\n")
        self.assertEqual(bh.classify(self.repo, "main", "review-tests"),
                         ("not-in-main", {"tests/review.rs": 1}))

    def test_a_changed_line_main_never_took_is_counted(self):
        self.branch("old", "a.txt", "theirs\n")
        Path(self.repo, "a.txt").write_text("ours\n")
        run(self.repo, "commit", "-qam", "change")
        self.assertEqual(bh.classify(self.repo, "main", "old"),
                         ("not-in-main", {"a.txt": 1}))

    # Review of #68 (AgentEvals #168): text likeness called these merged.
    def test_a_line_the_branch_removes_and_main_keeps_is_counted(self):
        Path(self.repo, "a.txt").write_text("one\nguard\n")
        run(self.repo, "commit", "-qam", "guard")
        self.branch("fix", "a.txt", "one\n")
        self.assertEqual(bh.classify(self.repo, "main", "fix"),
                         ("not-in-main", {"a.txt": 1}))

    def test_an_indentation_change_is_counted(self):
        Path(self.repo, "f.py").write_text("if x:\n    a()\nb()\n")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "f")
        self.branch("indent", "f.py", "if x:\n    a()\n    b()\n")
        self.assertEqual(bh.classify(self.repo, "main", "indent"),
                         ("not-in-main", {"f.py": 2}))

    # Review of #68 at ebf032b (AgentEvals #174): patch IDs ignored spaces.
    def test_a_whitespace_cleanup_in_main_does_not_hide_an_indent_fix(self):
        Path(self.repo, "f.py").write_text("if x:\n    a()\nb() \nc()\n")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "f")
        self.branch("fix", "f.py", "if x:\n    a()\n    b() \nc()\n")
        Path(self.repo, "f.py").write_text("if x:\n    a()\nb()\nc()\n")
        run(self.repo, "commit", "-qam", "strip trailing space")
        self.assertEqual(bh.classify(self.repo, "main", "fix")[0], "not-in-main")

    def test_a_change_made_only_in_a_merge_commit_is_counted(self):
        run(self.repo, "checkout", "-q", "-b", "side", "main")
        Path(self.repo, "s.txt").write_text("s\n")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "side")
        run(self.repo, "checkout", "-q", "main")
        run(self.repo, "merge", "-q", "--no-ff", "-m", "side", "side")
        run(self.repo, "checkout", "-q", "-b", "evil", "main~1")
        run(self.repo, "merge", "-q", "--no-ff", "--no-commit", "side")
        Path(self.repo, "a.txt").write_text("changed in the merge\n")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "merge with a change")
        run(self.repo, "checkout", "-q", "main")
        self.assertEqual(bh.classify(self.repo, "main", "evil")[0], "not-in-main")

    # Review of #68 at 6acca3e (AgentEvals #178): patch IDs ignore where a
    # hunk sits, and text decoding failed on bytes that are not UTF-8.
    def test_the_same_edit_in_a_repeated_block_elsewhere_is_not_a_merge(self):
        block = "[fighter]\nspeed = 1\njump = 2\nweight = 3\nreach = 4\nhp = 5\n"
        Path(self.repo, "t.toml").write_text(block * 3)
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "t")
        fixed = block.replace("weight = 3\n", "weight = 3\nguard = 1\n")
        self.branch("fix", "t.toml", block + fixed + block)
        Path(self.repo, "t.toml").write_text(fixed + block + block)
        run(self.repo, "commit", "-qam", "same line, first fighter")
        self.assertEqual(bh.classify(self.repo, "main", "fix")[0], "not-in-main")

    def test_the_same_edit_squash_merged_elsewhere_is_not_a_merge(self):
        block = "[fighter]\nspeed = 1\njump = 2\nweight = 3\nreach = 4\nhp = 5\n"
        Path(self.repo, "t.toml").write_text(block * 3)
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "t")
        fixed = block.replace("weight = 3\n", "weight = 3\nguard = 1\n")
        run(self.repo, "checkout", "-q", "-b", "fix", "main")
        for text in (block + fixed + block, block + fixed + block + "# end\n"):
            Path(self.repo, "t.toml").write_text(text)
            run(self.repo, "commit", "-qam", "step")
        run(self.repo, "checkout", "-q", "main")
        Path(self.repo, "t.toml").write_text(fixed + block + block + "# end\n")
        run(self.repo, "commit", "-qam", "same edit, first fighter")
        self.assertEqual(bh.classify(self.repo, "main", "fix")[0], "not-in-main")

    def test_a_non_utf8_file_in_main_does_not_hide_a_branch(self):
        Path(self.repo, "l.txt").write_bytes("caf\xe9\n".encode("latin-1"))
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "l")
        self.branch("fix", "a.txt", "two\n")
        Path(self.repo, "l.txt").write_bytes("caf\xe9 au lait\n".encode("latin-1"))
        run(self.repo, "commit", "-qam", "m")
        self.assertEqual(bh.classify(self.repo, "main", "fix"), ("not-in-main", {"a.txt": 2}))

    def test_a_branch_that_changes_a_binary_main_holds_is_classified(self):
        Path(self.repo, "s.png").write_bytes(b"\x89PNG\x00one")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "s")
        run(self.repo, "checkout", "-q", "-b", "fix", "main")
        Path(self.repo, "s.png").write_bytes(b"\x89PNG\x00two")
        run(self.repo, "commit", "-qam", "fix")
        run(self.repo, "checkout", "-q", "main")
        self.assertEqual(bh.classify(self.repo, "main", "fix")[0], "not-in-main")

    def test_added_lines_main_has_elsewhere_are_not_a_merge(self):
        Path(self.repo, "a.txt").write_text("one\ntwo\n")
        run(self.repo, "commit", "-qam", "two")
        self.branch("dup", "b.txt", "one\ntwo\n")
        self.assertEqual(bh.classify(self.repo, "main", "dup")[0], "not-in-main")

    def test_a_file_main_deleted_is_counted(self):
        self.branch("edit", "a.txt", "one\nmore\n")
        run(self.repo, "rm", "-q", "a.txt")
        run(self.repo, "commit", "-qm", "drop")
        self.assertEqual(bh.classify(self.repo, "main", "edit"),
                         ("not-in-main", {"a.txt": 1}))

    def test_merged_and_cherry_picked_branches_are_in_main(self):
        self.branch("merged", "m.txt", "m\n")
        self.branch("picked", "p.txt", "p\n")
        run(self.repo, "merge", "-q", "--no-ff", "-m", "merge", "merged")
        run(self.repo, "cherry-pick", "picked")
        self.assertEqual(bh.classify(self.repo, "main", "merged")[0], "in-main")
        self.assertEqual(bh.classify(self.repo, "main", "picked")[0], "in-main")

    def test_a_dedent_is_counted(self):
        Path(self.repo, "f.py").write_text("if x:\n    b()\n")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "f")
        self.branch("dedent", "f.py", "if x:\nb()\n")
        self.assertEqual(bh.classify(self.repo, "main", "dedent"),
                         ("not-in-main", {"f.py": 2}))

    # Each way of being in main, where no other way sees it.
    def test_squash_merged_then_its_lines_changed_is_in_main(self):
        self.two_commits("done")
        run(self.repo, "merge", "-q", "--squash", "done")
        run(self.repo, "commit", "-qm", "squash")
        Path(self.repo, "a.txt").write_text("four\n")
        run(self.repo, "commit", "-qam", "later")
        self.assertEqual(bh.classify(self.repo, "main", "done")[0], "in-main")

    def test_commits_picked_one_by_one_then_changed_are_in_main(self):
        self.two_commits("two")
        Path(self.repo, "other.txt").write_text("o\n")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "other")
        run(self.repo, "cherry-pick", "two~1", "two")
        Path(self.repo, "a.txt").write_text("four\n")
        run(self.repo, "commit", "-qam", "later")
        self.assertEqual(bh.classify(self.repo, "main", "two")[0], "in-main")

    def test_a_change_main_made_its_own_way_keeps_the_branch(self):
        # Main reached the same file in other steps. Only an exact change
        # counts as merged, so the branch is kept: a person decides.
        self.branch("same", "b.txt", "x\ny\n")
        for text in ("x\n", "x\ny\n"):
            Path(self.repo, "b.txt").write_text(text)
            run(self.repo, "add", "-A")
            run(self.repo, "commit", "-qm", text)
        self.assertEqual(bh.classify(self.repo, "main", "same")[0], "not-in-main")

    # From the review of #68 (AgentEvals #183), re-committed by the author.
    def test_a_change_in_a_merge_beside_picked_commits_is_counted(self):
        run(self.repo, "checkout", "-q", "-b", "side", "main")
        Path(self.repo, "s.txt").write_text("s\n")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "side")
        run(self.repo, "checkout", "-q", "-b", "fix", "main")
        Path(self.repo, "f.txt").write_text("f\n")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "f")
        run(self.repo, "merge", "-q", "--no-ff", "--no-commit", "side")
        Path(self.repo, "a.txt").write_text("changed in the merge\n")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "merge with a change")
        run(self.repo, "checkout", "-q", "main")
        run(self.repo, "merge", "-q", "--no-ff", "-m", "side", "side")
        run(self.repo, "cherry-pick", "fix~1")
        self.assertEqual(bh.classify(self.repo, "main", "fix")[0], "not-in-main")

    # From the review of #68 (AgentEvals #181), re-committed by the author.
    def test_the_same_edit_after_main_reorders_blocks_is_not_a_merge(self):
        def block(name):
            return f"[fighter.{name}]\nspeed = 1\njump = 2\nweight = 3\nreach = 4\nhp = 5\nend = 6\n\n"

        def fixed(name):
            return block(name).replace("weight = 3\n", "weight = 3\nguard = 1\n")

        Path(self.repo, "t.toml").write_text(block("a") + block("b"))
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "t")
        self.branch("fix", "t.toml", fixed("a") + block("b"))
        Path(self.repo, "t.toml").write_text(block("b") + block("a"))
        run(self.repo, "commit", "-qam", "b first")
        Path(self.repo, "t.toml").write_text(fixed("b") + block("a"))
        run(self.repo, "commit", "-qam", "guard b")
        self.assertEqual(bh.classify(self.repo, "main", "fix")[0], "not-in-main")

    def test_two_different_non_utf8_edits_are_not_a_merge(self):
        Path(self.repo, "l.txt").write_bytes(b"caf\xe9\n")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-qm", "l")
        run(self.repo, "checkout", "-q", "-b", "fix", "main")
        Path(self.repo, "l.txt").write_bytes(b"caf\xe8\n")
        run(self.repo, "commit", "-qam", "fix")
        run(self.repo, "checkout", "-q", "main")
        Path(self.repo, "l.txt").write_bytes(b"caf\xe0\n")
        run(self.repo, "commit", "-qam", "m")
        self.assertEqual(bh.classify(self.repo, "main", "fix")[0], "not-in-main")


class Branches(unittest.TestCase):
    def test_head_and_main_are_never_listed(self):
        with tempfile.TemporaryDirectory() as t:
            origin, clone = str(Path(t, "o")), str(Path(t, "c"))
            run(t, "init", "-q", "-b", "main", origin)
            run(origin, "-c", "user.email=a@studio.example", "-c", "user.name=a",
                "commit", "-q", "--allow-empty", "-m", "s")
            run(origin, "branch", "work")
            run(t, "clone", "-q", origin, clone)
            self.assertEqual(bh.remote_branches(clone, "origin/main"), ["work"])


class OpenPulls(unittest.TestCase):
    def setUp(self):
        self.saved = bh.get_json

    def tearDown(self):
        bh.get_json = self.saved

    def test_forks_are_left_out_and_every_page_is_read(self):
        def pr(ref, full):
            return {"head": {"ref": ref, "repo": {"full_name": full} if full else None}}
        pages = {1: [pr(f"b{i}", "Org/Repo") for i in range(99)] + [pr("fix", "someone/Repo")],
                 2: [pr("last", "org/repo"), pr("gone", None)]}
        bh.get_json = lambda path: pages[int(path.rsplit("=", 1)[1])]
        heads = bh.open_pr_heads("Org/Repo")
        self.assertIn("last", heads)
        self.assertNotIn("fix", heads)
        self.assertEqual(len(heads), 100)

    def test_main_never_raises(self):
        def fail(path):
            raise OSError("offline")
        bh.get_json = fail
        with tempfile.TemporaryDirectory() as t:
            origin, clone = str(Path(t, "o")), str(Path(t, "c"))
            run(t, "init", "-q", "-b", "main", origin)
            run(origin, "-c", "user.email=a@studio.example", "-c", "user.name=a",
                "commit", "-q", "--allow-empty", "-m", "s")
            run(t, "clone", "-q", origin, clone)
            run(origin, "checkout", "-q", "--orphan", "stray")
            run(origin, "-c", "user.email=a@studio.example", "-c", "user.name=a",
                "commit", "-q", "--allow-empty", "-m", "x")
            self.assertEqual(bh.main(["--git", clone, "--repo", "Org/Repo"]), 0)

    def test_a_failed_fetch_is_reported_not_raised(self):
        with tempfile.TemporaryDirectory() as t:
            run(t, "init", "-q", "-b", "main")
            run(t, "remote", "add", "origin", str(Path(t, "missing")))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(bh.main(["--git", t]), 0)
            self.assertTrue(out.getvalue().startswith("unknown      fetch failed"))


if __name__ == "__main__":
    unittest.main()
