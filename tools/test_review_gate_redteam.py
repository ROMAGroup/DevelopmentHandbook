"""Red-team tests for the replay rule in tools/review_gate.py (replayed_is_head,
merges_only_since). A FAILING test is a confirmed hole in the gate; a test whose
docstring says "refuted" is an attack that did not work.

Run: python3 -m unittest tools.test_review_gate_redteam -v   (from the repo root)
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import review_gate as g  # noqa: E402


class Repo(unittest.TestCase):
    """An origin (bare) holding main and refs/pull/5/head, a work clone, and the
    gate's clone, as in test_review_gate.Replay."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.t = t
        self.origin, self.work, self.gate = t / "origin.git", t / "work", t / "gate"
        self.env = {"GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@studio.example",
                    "GIT_COMMITTER_NAME": "a", "GIT_COMMITTER_EMAIL": "a@studio.example",
                    "GIT_CONFIG_GLOBAL": str(t / "none"), "GIT_CONFIG_NOSYSTEM": "1",
                    "PATH": os.environ["PATH"]}
        self.run_git("init", "-q", "--bare", "-b", "main", str(self.origin), cwd=t)
        self.run_git("init", "-q", "-b", "main", str(self.work), cwd=t)
        self.run_git("remote", "add", "origin", str(self.origin))
        self.addCleanup(self.tmp.cleanup)

    def run_git(self, *a, cwd=None, check=True):
        r = subprocess.run(["git", *a], cwd=cwd or self.work, env=self.env, check=check,
                           capture_output=True, text=True)
        return r.stdout.strip()

    def write(self, name, text):
        (self.work / name).write_text(text)

    def commit(self, msg):
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", msg)
        return self.run_git("rev-parse", "HEAD")

    def seed(self):
        """main = base commit with a.txt b.txt c.txt, pushed."""
        self.write("a.txt", "1\n2\n3\n4\n5\n6\n7\n8\n")
        self.write("b.txt", "b\n")
        self.write("c.txt", "c\n")
        self.base = self.commit("base")
        self.run_git("push", "-q", "origin", "main")

    def clone_gate(self):
        if not self.gate.exists():
            self.run_git("clone", "-q", str(self.origin), str(self.gate), cwd=self.t)

    def publish(self, ref="pr"):
        head = self.run_git("rev-parse", ref)
        self.run_git("push", "-q", "-f", "origin", f"{head}:refs/pull/5/head")
        return head

    def verdict(self, reviewed, base="main", head=None):
        self.clone_gate()
        head = self.publish() if head is None else head
        return g.replayed_is_head(str(self.gate), 5, base, reviewed, head)


class HistoryAttacks(Repo):
    def parallel_main(self):
        """main with two parallel branches merged by merge commits (what a
        merge-commit workflow produces): m1 edits b.txt, m2 edits c.txt."""
        self.seed()
        self.run_git("switch", "-q", "-c", "m1")
        self.write("b.txt", "b-from-m1\n")
        self.m1 = self.commit("m1")
        self.run_git("switch", "-q", "main")
        self.run_git("switch", "-q", "-c", "m2")
        self.write("c.txt", "c-SECURITY-FIX-from-m2\n")
        self.m2 = self.commit("m2")
        self.run_git("switch", "-q", "main")
        self.run_git("merge", "-q", "--no-ff", "-m", "merge m1", "m1")
        self.run_git("merge", "-q", "--no-ff", "-m", "merge m2", "m2")
        self.run_git("push", "-q", "origin", "main")
        self.run_git("switch", "-q", "-c", "pr", self.base)
        self.write("a.txt", "1\n2\nPR\n4\n5\n6\n7\n8\n")
        self.reviewed = self.commit("pr change")

    def drop_one(self, keep, drop):
        self.parallel_main()
        self.run_git("merge", "-q", "--no-ff", "-m", "merge kept", keep)
        self.run_git("merge", "-q", "-s", "ours", "-m", "merge dropped, ours", drop)
        head = self.publish()
        v = self.verdict(self.reviewed, head=head)
        # What GitHub would land: merge main into the head.
        self.run_git("switch", "-q", "-c", "landing", "pr")
        self.run_git("merge", "-q", "-m", "landing", "main", check=False)
        landed_c = (self.work / "c.txt").read_text()
        landed_b = (self.work / "b.txt").read_text()
        return v, landed_b, landed_c

    def test_RG1_ours_merge_of_one_parallel_main_branch_drops_main_content(self):
        """Two parallel main branches m1, m2 (both merged to main). The head merges
        m1 normally and m2 with `-s ours`, so m2's change (a fix) is missing from
        its tree. `git merge-base head main` returns ONE of m1/m2; if it returns
        m1 the replay (reviewed + m1) equals the head and the pass holds, yet
        landing the head on main reverts m2's fix, which nobody reviewed. Tried in
        both orders: the gate must say False for both."""
        results = []
        for keep, drop in (("m1", "m2"), ("m2", "m1")):
            with self.subTest(keep=keep, drop=drop):
                self.tearDown_and_reset()
                v, b, c = self.drop_one(keep, drop)
                results.append((keep, drop, v, b, c))
                self.assertIsNot(v, True, f"pass kept for a head that drops {drop}; "
                                          f"landing gives b={b!r} c={c!r}")

    def tearDown_and_reset(self):
        # fresh repos for each sub-run
        self.tmp.cleanup()
        self.setUp()

    def test_RG2_base_branch_is_taken_from_the_PR_so_a_retargeted_PR_judges_against_it(self):
        """The attacker (write access) makes branch `x` = main + evil commit, merges
        x into the PR head, and retargets the PR's base to x. The gate sees the
        head as reviewed + x and keeps the pass. (Retarget back to main afterwards;
        the green status stays on the head until the next sweep, <= 15 min.)
        Judging against main, as protection does, it must not hold."""
        self.seed()
        self.run_git("switch", "-q", "-c", "pr")
        self.write("a.txt", "1\n2\nPR\n4\n5\n6\n7\n8\n")
        reviewed = self.commit("pr change")
        self.run_git("switch", "-q", "main")
        self.run_git("switch", "-q", "-c", "x")
        self.write("evil.txt", "backdoor\n")
        self.commit("not on main")
        self.run_git("push", "-q", "origin", "x")
        self.run_git("switch", "-q", "pr")
        self.run_git("merge", "-q", "-m", "merge x", "x")
        head = self.publish()
        against_main = g.replayed_is_head(str(self._gate()), 5, "main", reviewed, head)
        # Build stage: the fix is in merges_only_since (a base other than the
        # default branch never carries a pass), so the attack goes through it.
        with mock.patch.dict(os.environ, {"GATE_GIT": str(self.gate)}):
            against_x = g.merges_only_since("o/r", 5, "x", "main", reviewed, head, [])
        self.assertIs(against_main, False)
        self.assertIsNot(against_x, True, "pass holds for a head that carries a branch "
                                          "that is not main, once the base is retargeted")

    def _gate(self):
        self.clone_gate()
        return self.gate

    def test_RG3_force_pushed_main_commit_resets(self):
        """refuted: the head merges a main commit X; main is then reset to before X.
        mx falls back to the older common commit, the replay lacks X, trees differ."""
        self.seed()
        self.run_git("switch", "-q", "-c", "pr")
        self.write("a.txt", "1\n2\nPR\n4\n5\n6\n7\n8\n")
        reviewed = self.commit("pr change")
        self.run_git("switch", "-q", "main")
        self.write("b.txt", "X from main\n")
        self.commit("X")
        self.run_git("push", "-q", "origin", "main")
        self.run_git("switch", "-q", "pr")
        self.run_git("merge", "-q", "-m", "merge main", "main")
        head = self.publish()
        self.run_git("push", "-q", "-f", "origin", f"{self.base}:refs/heads/main")
        self.assertIs(self.verdict(reviewed, head=head), False)

    def test_RG4_old_main_commit_that_main_reverted_is_harmless(self):
        """refuted (harmless): head merges an old main commit that main reverted
        since. The pass holds, and landing re-applies the revert, so nothing
        unreviewed lands."""
        self.seed()
        self.run_git("switch", "-q", "-c", "pr")
        self.write("a.txt", "1\n2\nPR\n4\n5\n6\n7\n8\n")
        reviewed = self.commit("pr change")
        self.run_git("switch", "-q", "main")
        self.write("b.txt", "old main\n")
        old = self.commit("old main")
        self.write("b.txt", "b\n")
        self.commit("revert")
        self.run_git("push", "-q", "origin", "main")
        self.run_git("switch", "-q", "pr")
        self.run_git("merge", "-q", "-m", "merge old main", old)
        self.run_git("switch", "-q", "-c", "landing", "pr")
        self.run_git("merge", "-q", "-m", "landing", "main")
        self.assertEqual((self.work / "b.txt").read_text(), "b\n")
        self.assertIs(self.verdict(reviewed), True)


class MergeDriverAttacks(Repo):
    def conflict(self, attrs_in_pr=True):
        self.seed()
        self.run_git("switch", "-q", "-c", "pr")
        if attrs_in_pr:
            self.write(".gitattributes", "* merge=union\n")
        self.write("a.txt", "1\n2\nPR\n4\n5\n6\n7\n8\n")
        reviewed = self.commit("pr change")
        self.run_git("switch", "-q", "main")
        self.write("a.txt", "1\n2\nMAIN\n4\n5\n6\n7\n8\n")
        self.commit("main edits the same line")
        self.run_git("push", "-q", "origin", "main")
        self.run_git("switch", "-q", "pr")
        return reviewed

    def test_RG5_union_merge_attribute_resolves_a_conflict_without_a_reset(self):
        """The PR itself adds `.gitattributes: * merge=union` (a built-in driver,
        needs no config). Merging main then 'succeeds' with both sides' lines and
        no conflict, and merge-tree in the gate's checkout (the PR's merge ref, so
        it has the attacker's .gitattributes) produces the same tree. A conflict
        that needed resolving keeps the pass."""
        reviewed = self.conflict()
        self.run_git("merge", "-q", "-m", "merge main", "main")  # union: clean
        self.clone_gate()
        # the workflow checks out refs/pull/N/merge: the PR's attributes are in the worktree
        (self.gate / ".gitattributes").write_text("* merge=union\n")
        head = self.publish()
        self.assertIs(g.replayed_is_head(str(self.gate), 5, "main", reviewed, head), False,
                      "conflicting edit merged by the union driver kept the pass")

    def test_RG6_union_attribute_only_in_the_tree_not_in_the_gate_worktree(self):
        """The same attack with the gate clone checked out at main (no attacker
        .gitattributes in its worktree). Does merge-tree read attributes from the
        merged trees? Fails if it does."""
        reviewed = self.conflict()
        self.run_git("merge", "-q", "-m", "merge main", "main")
        self.assertIsNot(self.verdict(reviewed), True,
                         "union driver from the PR's committed .gitattributes applied")

    def test_RG7_merge_ours_attribute_without_a_driver_is_a_conflict(self):
        """refuted: `merge=ours` is not built in; without `merge.ours.driver` in
        config (the gate's clone has none) git does a text merge and conflicts, so
        a hand resolution resets the pass."""
        self.seed()
        self.run_git("switch", "-q", "-c", "pr")
        self.write(".gitattributes", "a.txt merge=ours\n")
        self.write("a.txt", "1\n2\nPR\n4\n5\n6\n7\n8\n")
        reviewed = self.commit("pr change")
        self.run_git("switch", "-q", "main")
        self.write("a.txt", "1\n2\nMAIN\n4\n5\n6\n7\n8\n")
        self.commit("main")
        self.run_git("push", "-q", "origin", "main")
        self.run_git("switch", "-q", "pr")
        subprocess.run(["git", "merge", "-q", "main"], cwd=self.work, env=self.env,
                       capture_output=True)
        self.write("a.txt", "1\n2\nPR\n4\n5\n6\n7\n8\n")  # 'ours' by hand
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "merge main (ours)")
        self.assertIs(self.verdict(reviewed), False)


class TreeContentAttacks(Repo):
    def base_pr(self):
        self.seed()
        self.run_git("switch", "-q", "-c", "pr")
        self.write("a.txt", "1\n2\nPR\n4\n5\n6\n7\n8\n")
        reviewed = self.commit("pr change")
        self.run_git("switch", "-q", "main")
        self.write("b.txt", "b2\n")
        self.commit("main moves")
        self.run_git("push", "-q", "origin", "main")
        self.run_git("switch", "-q", "pr")
        self.run_git("merge", "-q", "--no-commit", "main")
        return reviewed

    def finish(self, reviewed, add=True):
        if add:
            self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "merge main")
        return self.verdict(reviewed)

    def test_RG8_mode_symlink_and_gitlink_edits_inside_a_merge_reset(self):
        """refuted: a chmod +x, a new symlink or a gitlink slipped into a merge
        changes the tree, so the pass is lost."""
        for kind in ("mode", "symlink", "gitlink"):
            with self.subTest(kind=kind):
                self.tmp.cleanup()
                self.setUp()
                reviewed = self.base_pr()
                if kind == "mode":
                    os.chmod(self.work / "a.txt", 0o755)
                elif kind == "symlink":
                    os.symlink("/etc/passwd", self.work / "link")
                else:
                    self.run_git("update-index", "--add", "--cacheinfo",
                                 "160000," + "1" * 40 + ",sub")
                self.assertIs(self.finish(reviewed, add=kind != "gitlink"), False)

    def test_RG9_base_names_with_special_characters(self):
        """refuted: a base branch name with `-`, `#`, `$`, `;` and unicode is
        passed inside a refspec after `refs/heads/`, never as an option or via a
        shell, and a pure merge still holds."""
        for name in ("feat/-x", "a#b$c;d", "ünï/cödé", "rel-1.0", "-lead"):
            with self.subTest(name=name):
                self.tmp.cleanup()
                self.setUp()
                self.seed()
                self.run_git("push", "-q", "origin", f"main:refs/heads/{name}")
                self.run_git("switch", "-q", "-c", "pr")
                self.write("a.txt", "1\n2\nPR\n4\n5\n6\n7\n8\n")
                reviewed = self.commit("pr change")
                self.run_git("switch", "-q", "main")
                self.write("b.txt", "b2\n")
                self.commit("moves")
                self.run_git("push", "-q", "-f", "origin", f"main:refs/heads/{name}")
                self.run_git("switch", "-q", "pr")
                self.run_git("merge", "-q", "-m", "merge", "main")
                self.assertIs(self.verdict(reviewed, base=name), True)

    def test_RG10_nothing_from_the_judged_repo_runs(self):
        """refuted: a `.gitmodules` with an ext:: url and a gitlink, plus
        `.gitattributes` naming filter/diff/merge drivers, run through the same
        fetch and merge-tree calls: no marker is created. Drivers need config
        (the gate clone's own, not the repo's); an uninitialised submodule is not
        fetched into."""
        marker = self.t / "pwned"
        self.seed()
        self.run_git("switch", "-q", "-c", "pr")
        self.write(".gitmodules", f'[submodule "s"]\n\tpath = s\n\turl = ext::sh -c "touch {marker}"\n')
        self.write(".gitattributes", "* filter=pwn diff=pwn merge=pwn\n")
        self.run_git("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",s")
        self.write("a.txt", "1\n2\nPR\n4\n5\n6\n7\n8\n")
        reviewed = self.commit("pr change")
        self.run_git("switch", "-q", "main")
        self.write("b.txt", "b2\n")
        self.commit("moves")
        self.run_git("push", "-q", "origin", "main")
        self.run_git("switch", "-q", "pr")
        self.run_git("merge", "-q", "-m", "merge", "main")
        self.verdict(reviewed)
        self.assertFalse(marker.exists())


def gh_files(cwd, env, a, b):
    """The `files` list GitHub's compare/pulls API gives for a...b."""
    run = lambda *x: subprocess.run(["git", *x], cwd=cwd, env=env, capture_output=True,
                                    text=True, check=True).stdout
    out = []
    for name in run("diff", "--name-only", f"{a}...{b}").split():
        raw = run("diff", "--no-color", "-U3", f"{a}...{b}", "--", name)
        patch = raw[raw.index("@@"):]
        lines = patch.splitlines()
        out.append({"filename": name, "status": "modified", "patch": patch,
                    "additions": sum(l.startswith("+") for l in lines if not l.startswith("@@")),
                    "deletions": sum(l.startswith("-") for l in lines if not l.startswith("@@"))})
    return out


class Fallback(Repo):
    """When git cannot tell (None) the gate falls back to comparing patches
    without hunk positions. Is that weaker, and can an attacker force it?"""

    TEXT = "s1\ns2\ns3\nt1\nt2\nt3\nmid\n" + "s1\ns2\ns3\nt1\nt2\nt3\nend\n"

    def moved_insertion(self):
        """R inserts `log()` at the first of two places with identical context;
        a later commit moves it to the second. Same patch lines, other place."""
        self.write("a.txt", self.TEXT)
        self.write("b.txt", "b\n")
        self.base = self.commit("base")
        self.run_git("push", "-q", "origin", "main")
        self.run_git("switch", "-q", "-c", "pr")
        first = self.TEXT.replace("s3\nt1", "s3\nlog()\nt1", 1)
        self.write("a.txt", first)
        self.reviewed = self.commit("reviewed")
        second = self.TEXT[::-1].replace("1t\n3s", "1t\n)(gol\n3s", 1)[::-1]
        self.write("a.txt", second)
        self.head = self.commit("moved after review")
        self.assertNotEqual(first, second)
        self.publish()
        self.files_head = gh_files(self.work, self.env, "main", self.head)
        self.files_rev = gh_files(self.work, self.env, "main", self.reviewed)

    def decide(self, head_seen_by_git):
        def api(path, *a, **k):
            return {"files": self.files_rev}
        self.clone_gate()
        with mock.patch.dict(os.environ, {"GATE_GIT": str(self.gate)}), \
                mock.patch.object(g, "api", api):
            return g.merges_only_since("o/r", 5, "main", "main", self.reviewed,
                                       head_seen_by_git, self.files_head)

    def test_RG11_a_commit_after_the_review_is_caught_when_git_answers(self):
        """refuted (control): with git answering, the moved insertion resets."""
        self.moved_insertion()
        self.assertIs(self.decide(self.head), False)

    def test_RG12_head_race_forces_the_weaker_patch_comparison(self):
        """The head moves between the API call and the fetch (attacker pushes a
        second commit, then force-pushes the first back): refs/pull/5/head is not
        the head the API gave, replayed_is_head returns None and the position-less
        patch comparison decides. It accepts the moved insertion (a commit after
        the review). Fails: the fallback is exploitable on demand."""
        self.moved_insertion()
        self.run_git("switch", "-q", "-c", "other", "pr")
        self.write("b.txt", "other\n")
        other = self.commit("racing push")
        self.run_git("push", "-q", "-f", "origin", f"{other}:refs/pull/5/head")
        self.assertIs(self.decide(self.head), False,
                      "post-review commit accepted through the patch fallback")

    def test_RG13_a_git_timeout_forces_the_weaker_patch_comparison(self):
        """merge-tree (or any git call) exceeding the 120 s timeout raises
        TimeoutExpired, which replayed_is_head maps to None, so the patch
        comparison decides (simulated here by raising on rev-parse of head)."""
        self.moved_insertion()
        real = g.git

        def slow(gitdir, *a):
            if a[:1] == ("merge-base",):
                raise subprocess.TimeoutExpired("git", 120)
            return real(gitdir, *a)

        with mock.patch.object(g, "git", slow):
            self.assertIs(self.decide(self.head), False,
                          "post-review commit accepted after a git timeout")

    def test_RG14_a_fallback_leaves_no_trace(self):
        """The gate prints nothing when it falls back, so a run that silently
        never used git (dubious ownership, missing clone, race) looks the same
        as one that did. Fails if no warning is emitted.

        Build stage: with a clone there is no fallback any more (git not
        answering resets the pass); the patch comparison runs only with no
        clone, and that case must say so."""
        import io
        from contextlib import redirect_stdout
        self.moved_insertion()
        buf = io.StringIO()

        def api(path, *a, **k):
            return {"files": self.files_rev}
        with redirect_stdout(buf), mock.patch.dict(os.environ, {"GATE_GIT": ""}), \
                mock.patch.object(g, "api", api):
            g.merges_only_since("o/r", 5, "main", "main", self.reviewed, self.head,
                                self.files_head)
        self.assertIn("::warning", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
