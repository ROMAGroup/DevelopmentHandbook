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


if __name__ == "__main__":
    unittest.main()
