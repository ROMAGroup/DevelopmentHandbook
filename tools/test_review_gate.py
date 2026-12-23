"""Tests for tools/review_gate.py. Run: python3 -m unittest discover -s tools"""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import review_gate as g  # noqa: E402

HEAD = "a" * 40
OLD = "b" * 40


def appr(sha=HEAD, reviewer="session_rev", result="pass", at="2026-12-12T10:00:00Z"):
    return {"schema": g.SCHEMA, "repo": "ROMAGroup/X", "pr": 5, "head_sha": sha,
            "reviewer": reviewer, "reviewed_at": at, "result": result, "notes": ""}


AUTH = {"session_author"}
never = lambda sha: False
always = lambda sha: True


class Size(unittest.TestCase):
    def test_lock_files_data_and_pictures_do_not_count(self):
        files = [{"filename": "src/a.rs", "additions": 100, "deletions": 20},
                 {"filename": "Cargo.lock", "additions": 900, "deletions": 0},
                 {"filename": "web/package-lock.json", "additions": 500, "deletions": 0},
                 {"filename": "results/systems/x.json", "additions": 400, "deletions": 0},
                 {"filename": "reviews/findings/a.json", "additions": 30, "deletions": 0},
                 {"filename": "web/public/guide/a.png", "additions": 0, "deletions": 0},
                 {"filename": "src/lockfile.rs", "additions": 10, "deletions": 0}]
        self.assertEqual(g.counted_lines(files), 130)

    def test_moving_a_file_out_of_an_uncounted_path_counts(self):
        # PR 1 adds 1,000 lines of code as results/x.rs or art/x.svg (uncounted);
        # PR 2 renames it to src/x.rs, which GitHub lists as 0 changed lines.
        for old in ("results/x.rs", "reviews/x.py", "art/x.svg", "Cargo.lock"):
            files = [{"filename": "src/x.rs", "previous_filename": old,
                      "status": "renamed", "additions": 0, "deletions": 0}]
            self.assertGreaterEqual(g.counted_lines(files), g.LARGE_LINES, old)
        moved_data = [{"filename": "results/b/x.json", "previous_filename": "results/a/x.json",
                       "status": "renamed", "additions": 0, "deletions": 0}]
        self.assertEqual(g.counted_lines(moved_data), 0)


class Decide(unittest.TestCase):
    # Every PR waits for review, whatever its size (studio lead, 2026-12-18,
    # after Driftlight #21 self-merged a regression at under 300 lines).
    def test_small_pr_with_no_verdict_waits(self):
        for lines in (0, 3, 299):
            state, desc = g.decide(lines, HEAD, [], AUTH, never)
            self.assertEqual(state, "pending", lines)
            self.assertIn("waiting for review", desc)

    def test_small_pr_with_changes_requested_is_blocked(self):
        state, desc = g.decide(52, HEAD, [appr(result="changes-requested")], AUTH, never)
        self.assertEqual(state, "failure")
        self.assertIn("changes requested", desc)
        # Merging main in afterwards does not clear it.
        self.assertEqual(g.decide(52, HEAD, [appr(sha=OLD, result="changes-requested")],
                                  AUTH, always)[0], "failure")

    def test_small_pr_with_a_pass_on_its_head_is_green(self):
        state, desc = g.decide(52, HEAD, [appr()], AUTH, never)
        self.assertEqual(state, "success")
        self.assertIn("passed by session_rev", desc)

    def test_small_pr_with_a_pass_on_an_older_head_waits(self):
        state, desc = g.decide(52, HEAD, [appr(sha=OLD)], AUTH, never)
        self.assertEqual(state, "pending")
        self.assertIn("needs another pass", desc)

    def test_small_pr_reviewed_only_by_its_own_session_waits(self):
        state, _ = g.decide(52, HEAD, [appr(reviewer="session_me")], {"session_me"}, never)
        self.assertEqual(state, "pending")

    def test_a_pr_that_only_adds_review_records_needs_no_review(self):
        added = [{"filename": "reviews/approvals/romagroup-x-5-aaaaaaaaaaaa.json",
                  "status": "added"}, {"filename": "reviews/2026-12-18-x-5.md", "status": "added"}]
        self.assertTrue(g.records_only(g.LEDGER, added))
        self.assertTrue(g.records_only(g.LEDGER.lower(), added))
        self.assertEqual(g.decide(20, HEAD, [], AUTH, never, records=True)[0], "success")
        # Anything else in the ledger, or the same files elsewhere, waits.
        for files in ([dict(added[0], status="modified")], [dict(added[0], status="removed")],
                      [dict(added[0], status="renamed", previous_filename="harness/x.py")],
                      added + [{"filename": "harness/gate.py", "status": "added"}],
                      [{"filename": "results/x.json", "status": "added"}],
                      [{"filename": "reviewsx/tool.py", "status": "added"}],
                      [{"filename": "reviews", "status": "added"}], []):
            self.assertFalse(g.records_only(g.LEDGER, files), files)
        self.assertFalse(g.records_only("ROMAGroup/SourceControl", added))

    def test_large_pr_waits(self):
        state, desc = g.decide(300, HEAD, [], AUTH, never)
        self.assertEqual(state, "pending")
        self.assertIn("waiting for review", desc)

    def test_pass_on_head(self):
        self.assertEqual(g.decide(900, HEAD, [appr()], AUTH, never)[0], "success")

    def test_changes_requested_fails(self):
        self.assertEqual(g.decide(900, HEAD, [appr(result="changes-requested")], AUTH, never)[0],
                         "failure")

    def test_latest_review_on_head_wins(self):
        apps = [appr(result="changes-requested", at="2026-12-12T09:00:00Z"), appr()]
        self.assertEqual(g.decide(900, HEAD, apps, AUTH, never)[0], "success")
        apps = [appr(at="2026-12-12T09:00:00Z"), appr(result="changes-requested")]
        self.assertEqual(g.decide(900, HEAD, apps, AUTH, never)[0], "failure")

    def test_own_session_pass_must_say_it_is_one(self):
        for kind in ({}, {"review_kind": "independent"}):
            state, desc = g.decide(900, HEAD, [appr(reviewer="session_me") | kind],
                                   {"session_me"}, never)
            self.assertEqual(state, "pending")
            self.assertIn("without review_kind same-session", desc)

    def test_own_session_is_recognized_however_it_is_written(self):
        # The approval format doesn't fix how `reviewer` is written; the PR's
        # session is found as a link or trailer. The same session must match.
        for written in ("https://claude.ai/code/session_me", "session_me ",
                        "Claude-Session: https://claude.ai/code/session_me"):
            state, _ = g.decide(900, HEAD, [appr(reviewer=written)], {"session_me"}, never)
            self.assertEqual(state, "pending", written)

    def test_old_pass_holds_only_through_merges(self):
        self.assertEqual(g.decide(900, HEAD, [appr(sha=OLD)], AUTH, always)[0], "success")
        state, desc = g.decide(900, HEAD, [appr(sha=OLD)], AUTH, never)
        self.assertEqual(state, "pending")
        self.assertIn("new commits", desc)

    def test_changes_requested_still_holds_after_merging_main(self):
        # Passed at OLD, then changes requested (at OLD, or at a later head
        # that only merged main). Merging main again must not revive the pass.
        apps = [appr(sha=OLD, at="2026-12-12T09:00:00Z"),
                appr(sha=OLD, result="changes-requested", at="2026-12-12T10:00:00Z")]
        self.assertNotEqual(g.decide(900, HEAD, apps, AUTH, always)[0], "success")
        apps = [appr(sha=OLD, at="2026-12-12T09:00:00Z"),
                appr(sha="c" * 40, result="changes-requested", at="2026-12-12T10:00:00Z")]
        self.assertNotEqual(g.decide(900, HEAD, apps, AUTH, always)[0], "success")


def own(**kw):
    return appr(**{"reviewer": "session_author", **kw}) | {"review_kind": "same-session"}


T9, T11 = "2026-12-12T09:00:00Z", "2026-12-12T11:00:00Z"


class SameSession(unittest.TestCase):
    """Studio lead, 2026-12-21: the coding agent runs its own reviews. The
    record says so, and it never outranks another session's refusal."""

    def decide(self, apps, merged=never, changed=never):
        return g.decide(52, HEAD, apps, AUTH, merged, changed_since=changed)

    def test_a_marked_own_pass_on_the_head_is_green_and_says_what_it_is(self):
        self.assertEqual(self.decide([own()]),
                         ("success", "52 lines: passed by same-session review session_author"))

    def test_a_marked_own_pass_needs_the_current_head(self):
        self.assertEqual(self.decide([own(sha=OLD)])[0], "pending")
        state, desc = self.decide([own(sha=OLD)], always)
        self.assertEqual(state, "success")
        self.assertIn("same-session review", desc)

    def test_own_changes_requested_holds_marked_or_not(self):
        for a in (own(result="changes-requested"),
                  appr(reviewer="session_author", result="changes-requested")):
            self.assertEqual(self.decide([a])[0], "failure")
            self.assertEqual(self.decide([own(at=T11), a])[0], "success")
            self.assertEqual(self.decide([own(at=T9), a])[0], "failure")

    def test_own_pass_never_clears_another_sessions_refusal_of_the_same_changes(self):
        refusal = appr(result="changes-requested", at=T9)
        self.assertEqual(self.decide([refusal, own(at=T11)])[0], "failure")
        # Merging main in changes nothing: the refusal at OLD still holds.
        refusal = appr(sha=OLD, result="changes-requested", at=T9)
        self.assertEqual(self.decide([refusal, own(at=T11)], always)[0], "failure")
        # Not shown to be other changes: it still holds, alone too.
        self.assertEqual(self.decide([refusal, own(at=T11)], never, never)[0], "failure")
        self.assertEqual(self.decide([refusal], never, never)[0], "failure")
        self.assertEqual(g.decide(52, HEAD, [refusal, own(at=T11)], AUTH, never)[0], "failure")
        # Other changes: the fix is there to review, so the pass counts.
        self.assertEqual(self.decide([refusal, own(at=T11)], never, always)[0], "success")
        # Only a refusal lasts that way; an old pass needs a proven merge.
        self.assertEqual(self.decide([appr(sha=OLD)], never, never)[0], "pending")
        # Another session's later pass clears it.
        self.assertEqual(self.decide([refusal, appr(at=T11)], always)[0], "success")

    def test_own_refusal_after_another_sessions_pass_holds(self):
        apps = [appr(at=T9), own(result="changes-requested", at=T11)]
        self.assertEqual(self.decide(apps)[0], "failure")
        apps = [appr(at=T11), own(result="changes-requested", at=T9)]
        self.assertEqual(self.decide(apps)[0], "success")

    def test_another_sessions_pass_is_named_as_such(self):
        self.assertEqual(self.decide([own(at=T11), appr(at=T9)])[1],
                         "52 lines: passed by session_rev")

    def test_a_marked_pass_from_another_session_counts_as_the_weaker_kind(self):
        a = appr(at=T11) | {"review_kind": "same-session"}
        self.assertEqual(self.decide([a])[0], "success")
        self.assertEqual(self.decide([appr(result="changes-requested", at=T9), a])[0], "failure")

    def test_the_mark_on_another_sessions_refusal_does_not_weaken_it(self):
        refusal = appr(result="changes-requested", at=T9) | {"review_kind": "same-session"}
        self.assertEqual(self.decide([refusal, own(at=T11)])[0], "failure")

    def test_an_own_pass_does_not_count_with_no_author_session(self):
        self.assertEqual(g.decide(52, HEAD, [own()], set(), never)[0], "pending")

    def test_the_record(self):
        ok = own() | {"notes": "ran the tests"}
        self.assertEqual(g.valid_approval(ok, "ROMAGroup/X", 5), [])
        for bad in ({"notes": " \n"}, {"review_kind": "self"}, {"review_kind": ""},
                    {"review_kind": None}, {"review_kind": ["same-session"]}):
            self.assertEqual(len(g.valid_approval(ok | bad, "ROMAGroup/X", 5)), 1, bad)
            # A refusal is never dropped over its label.
            self.assertEqual(g.valid_approval(ok | bad | {"result": "changes-requested"},
                                              "ROMAGroup/X", 5), [])


class NoAuthorSession(unittest.TestCase):
    # DevelopmentHandbook #76: with no Claude-Session line the author set was
    # empty, so the author's own pass counted as independent.
    def test_an_empty_author_set_never_succeeds(self):
        for apps in ([], [appr()], [appr(sha=OLD)], [appr(reviewer="session_author")]):
            for merged in (never, always):
                state, desc = g.decide(5, HEAD, apps, set(), merged)
                self.assertEqual(state, "pending", apps)
                self.assertIn("no author session", desc)

    def test_record_only_prs_still_need_no_session(self):
        self.assertEqual(g.decide(5, HEAD, [], set(), never, records=True)[0], "success")

    def test_a_pr_with_no_session_line_finds_none(self):
        pr = {"body": "Fixes a typo.", "user": {"login": "roma-agent"}}
        commits = [{"commit": {"message": "Fix typo"}, "author": {"login": "roma-agent"}}]
        self.assertEqual(g.sessions_of(pr, commits), set())
        self.assertFalse(g.bots_only(pr, commits))

    def test_a_bot_only_pr_uses_its_accounts(self):
        pr = {"user": {"login": "dependabot[bot]"}}
        commits = [{"author": {"login": "dependabot[bot]"}, "committer": {"login": "web-flow"}}]
        self.assertTrue(g.bots_only(pr, commits))
        authors = g.logins_of(pr, commits)
        self.assertEqual(g.decide(5, HEAD, [appr()], authors, never)[0], "success")

    def test_an_agent_commit_on_a_bot_pr_is_not_bot_only(self):
        pr = {"user": {"login": "dependabot[bot]"}}
        for extra in ({"author": {"login": "roma-agent"}, "committer": {"login": "web-flow"}},
                      {"author": None, "committer": {"login": "web-flow"}},
                      {"author": {"login": "dependabot[bot]"}, "committer": {"login": "roma-agent"}}):
            commits = [{"author": {"login": "dependabot[bot]"}, "committer": {"login": "web-flow"}},
                       extra]
            self.assertFalse(g.bots_only(pr, commits), extra)


class DeployFiles(unittest.TestCase):
    def test_small_pr_that_changes_deploy_files_needs_a_pass(self):
        files = [{"filename": "deploy/fly/pipeline.sh"}, {"filename": ".github/workflows/deploy.yml"},
                 {"filename": ".github/workflows/ci.yml"}, {"filename": "docs/deploy/x.md"},
                 {"filename": ".github/workflows/deploy/x.yml"}]
        self.assertEqual(g.guarded(files),
                         [".github/workflows/deploy.yml", "deploy/fly/pipeline.sh"])
        guards = g.guarded(files)
        state, desc = g.decide(3, HEAD, [], AUTH, never, guards)
        self.assertEqual(state, "pending")
        self.assertIn("changes .github/workflows/deploy.yml", desc)
        self.assertEqual(g.guarded([{"filename": "src/deploy.rs"}]), [])
        self.assertEqual(g.guarded([{"filename": ".github/workflows/deploy-preview.yml"}]),
                         [".github/workflows/deploy-preview.yml"])


class DeployGuardHoles(unittest.TestCase):
    """Independent review of DevelopmentHandbook #66 (session_01DUMY7roQC735gDg4FgVwvg)."""

    def test_renaming_a_deploy_file_away_still_needs_a_pass(self):
        # GitHub lists a rename under its new name, with the old one in
        # previous_filename: moving the deploy workflow to cd.yml and editing
        # it to print the token must not skip review.
        for old, new in [(".github/workflows/deploy.yml", ".github/workflows/cd.yml"),
                         ("deploy/fly/pipeline.sh", "scripts/pipeline.sh")]:
            files = [{"filename": new, "previous_filename": old, "status": "renamed",
                      "additions": 2, "deletions": 1}]
            self.assertEqual(g.guarded(files), [new], old)

    def test_the_providers_deploy_config_needs_a_pass(self):
        # Rivet's pipeline deploys with fly.toml at the repo root: machine
        # size and volumes there cost money and ship on merge.
        self.assertEqual(g.guarded([{"filename": "fly.toml"}]), ["fly.toml"])

    def test_check_holds_a_small_deploy_change(self):
        # The wiring in check(), not only guarded(): a 3-line change to the
        # deploy script with no pass waits, and the status names the file.
        from unittest import mock
        calls = {
            "/repos/ROMAGroup/X/pulls/5": {"head": {"sha": HEAD}, "base": {"ref": "main"},
                                           "body": "https://claude.ai/code/session_author"},
            "/repos/ROMAGroup/X/pulls/5/files": [
                {"filename": "deploy/fly/pipeline.sh", "status": "modified",
                 "additions": 2, "deletions": 1}],
            "/repos/ROMAGroup/X/pulls/5/commits": [],
            f"/repos/{g.LEDGER}/git/trees/HEAD:{g.APPROVALS}": {"tree": [], "truncated": False},
        }
        posted = []

        def api(path, method="GET", body=None):
            if method == "POST":
                posted.append(body["description"])
            return calls.get(path.split("?")[0])
        with mock.patch.object(g, "api", api):
            self.assertEqual(g.check("ROMAGroup/X", 5, post=True, quiet=True)[0], "pending")
        self.assertEqual(posted, ["changes deploy/fly/pipeline.sh: waiting for review"])

    def test_a_null_previous_filename_is_no_old_name(self):
        # Present but null, not only absent: neither reader may crash on it,
        # which would leave the PR with no status.
        files = [{"filename": n, "previous_filename": None, "status": "modified",
                  "additions": 2, "deletions": 1} for n in ("src/a.rs", "fly.toml")]
        self.assertEqual(g.guarded(files), ["fly.toml"])
        self.assertEqual(g.counted_lines(files), 6)


class CheckWithNoSession(unittest.TestCase):
    """check()'s wiring for #76: only a bot-only PR stands in its accounts."""

    def run_check(self, opener, commit_logins, body="No session line here."):
        from unittest import mock
        repo = "ROMAGroup/X"
        pr = {"head": {"sha": HEAD}, "base": {"ref": "main"}, "body": body,
              "user": {"login": opener}, "changed_files": 1,
              "commits": len(commit_logins)}
        commits = [{"commit": {"message": "Change a"}, "author": {"login": a},
                    "committer": {"login": "web-flow"}} for a in commit_logins]
        calls = {f"/repos/{repo}/pulls/5": pr,
                 f"/repos/{repo}/pulls/5/files": [{"filename": "src/a.rs", "status": "modified",
                                                    "additions": 2, "deletions": 1}],
                 f"/repos/{repo}/pulls/5/commits": commits}
        with mock.patch.object(g, "approvals_for", lambda r, n: [appr()]), \
                mock.patch.object(g, "api", lambda path, method="GET", body=None:
                                  calls.get(path.split("?")[0])):
            return g.check(repo, 5, quiet=True)

    def test_an_agent_pr_with_no_session_line_waits_even_with_a_pass(self):
        # Its accounts must not stand in: the pass could be its own session's.
        for opener, logins in (("roma-agent", ["roma-agent"]),
                               ("roma-agent", ["dependabot[bot]"]),
                               ("dependabot[bot]", ["roma-agent"])):
            state, desc = self.run_check(opener, logins)[:2]
            self.assertEqual(state, "pending", (opener, logins))

    def test_a_dependabot_pr_counts_a_pass(self):
        self.assertEqual(self.run_check("dependabot[bot]", ["dependabot[bot]"])[0], "success")

    def test_a_session_line_still_decides(self):
        body = "Claude-Session: https://claude.ai/code/session_author"
        self.assertEqual(self.run_check("roma-agent", ["roma-agent"], body)[0], "success")

    def test_a_session_line_on_a_bot_only_pr_still_decides(self):
        # A session that worked on Dependabot's PR is its author: the bot's
        # accounts must not replace it, or its own unmarked pass would count.
        body = "Claude-Session: https://claude.ai/code/session_rev"
        self.assertEqual(self.run_check("dependabot[bot]", ["dependabot[bot]"], body)[0], "pending")


class EveryPrWaits(unittest.TestCase):
    """The wiring in check(): a small PR fetches its verdicts and waits."""

    RECORD = {"filename": "reviews/approvals/romagroup-x-5-aaaaaaaaaaaa.json",
              "status": "added", "additions": 9, "deletions": 0}

    def run_check(self, repo, files, ledger, changed=None):
        from unittest import mock
        pr = {"head": {"sha": HEAD}, "base": {"ref": "main"},
              "body": "https://claude.ai/code/session_author"}
        if changed != "absent":
            pr["changed_files"] = len(files) if changed is None else changed
        calls = {
            f"/repos/{repo}/pulls/5": pr,
            f"/repos/{repo}/pulls/5/files": files,
            f"/repos/{repo}/pulls/5/commits": [],
        }
        fetched = []

        def approvals(r, n):
            fetched.append((r, n))
            return ledger
        with mock.patch.object(g, "approvals_for", approvals), \
                mock.patch.object(g, "api", lambda path, method="GET", body=None:
                                  calls.get(path.split("?")[0])):
            return g.check(repo, 5, quiet=True)[0], fetched

    def test_a_small_pr_waits_then_follows_its_verdict(self):
        files = [{"filename": "src/a.rs", "status": "modified", "additions": 2, "deletions": 1}]
        self.assertEqual(self.run_check("ROMAGroup/X", files, []),
                         ("pending", [("ROMAGroup/X", 5)]))
        self.assertEqual(self.run_check("ROMAGroup/X", files, [appr()])[0], "success")
        self.assertEqual(self.run_check("ROMAGroup/X", files,
                                        [appr(result="changes-requested")])[0], "failure")

    def test_a_records_only_ledger_pr_goes_green_without_a_verdict(self):
        self.assertEqual(self.run_check(g.LEDGER, [self.RECORD], []), ("success", []))

    def test_a_cut_short_file_list_is_never_records_only(self):
        # Review of #69 (AgentEvals #194): GitHub lists at most 3000 files of
        # a PR, so 3000 added records could hide a code change listed after
        # them. The PR's own count must match the listing, and a missing
        # count is not a match.
        self.assertEqual(self.run_check(g.LEDGER, [self.RECORD], [], changed=3001)[0], "pending")
        self.assertEqual(self.run_check(g.LEDGER, [self.RECORD], [], changed="absent")[0],
                         "pending")


class Records(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(g.valid_approval(appr(), "ROMAGroup/X", 5), [])

    def test_wrong_pr_short_sha_bad_result(self):
        a = appr(sha="abc123", result="lgtm")
        errs = g.valid_approval(a, "ROMAGroup/X", 6)
        self.assertEqual(len(errs), 3, errs)

    def test_missing_field(self):
        a = appr()
        del a["reviewer"]
        self.assertTrue(g.valid_approval(a, "ROMAGroup/X", 5))

    def test_each_wrong_field_alone_is_refused(self):
        # File names don't settle it: X-5's PR 12 is stored as romagroup-x-5-12-,
        # which X's PR 5 finds too.
        for bad in ({"schema": "roma.review-approval/0"}, {"repo": "ROMAGroup/X-5"}, {"pr": 12},
                    {"head_sha": HEAD[:12]}, {"result": "lgtm"}):
            self.assertEqual(len(g.valid_approval(appr() | bad, "ROMAGroup/X", 5)), 1, bad)
        self.assertEqual(g.valid_approval(appr(), "romagroup/x", 5), [])

    def test_file_prefix_does_not_match_longer_pr_numbers(self):
        self.assertEqual(g.prefix("ROMAGroup/X", 5), "romagroup-x-5-")
        self.assertFalse("romagroup-x-51-aaaa.json".startswith(g.prefix("ROMAGroup/X", 5)))


class Sessions(unittest.TestCase):
    def test_sessions_from_body_and_trailers(self):
        pr = {"body": "https://claude.ai/code/session_01ABC"}
        commits = [{"commit": {"message": "x\n\nClaude-Session: https://claude.ai/code/session_02DEF"}}]
        self.assertEqual(g.sessions_of(pr, commits), {"session_01ABC", "session_02DEF"})
        # GitHub sends null for an empty description; a trailer may hold the bare id.
        commits[0]["commit"]["message"] = "x\n\nClaude-Session: session_03GHI"
        self.assertEqual(g.sessions_of({"body": None}, commits), {"session_03GHI"})


class FakeGitHub:
    """Serves check() the API answers for ROMAGroup/X#5, head HEAD, passed at OLD."""

    def __init__(self, head_patch, old_patch, new_commits):
        self.calls = {
            "/repos/ROMAGroup/X/pulls/5": {"head": {"sha": HEAD}, "base": {"ref": "main"},
                                           "body": "https://claude.ai/code/session_author"},
            "/repos/ROMAGroup/X/pulls/5/files": [
                {"filename": "src/a.rs", "status": "modified", "additions": 400,
                 "deletions": 0, "sha": "1" * 40, "patch": head_patch}],
            "/repos/ROMAGroup/X/pulls/5/commits": [],
            f"/repos/{g.LEDGER}/git/trees/HEAD:{g.APPROVALS}": {"truncated": False, "tree": [
                {"path": f"romagroup-x-5-{OLD[:12]}.json", "type": "blob", "sha": "approval"}]},
            f"/repos/{g.LEDGER}/git/blobs/approval": blob(appr(sha=OLD)),
            f"/repos/ROMAGroup/X/compare/{OLD}...{HEAD}": {"status": "ahead",
                                                          "commits": new_commits},
            f"/repos/ROMAGroup/X/compare/main...{OLD}": {"status": "ahead", "files": [
                {"filename": "src/a.rs", "status": "modified", "additions": 400,
                 "deletions": 0, "sha": "2" * 40, "patch": old_patch}]},
        }

    def api(self, path, method="GET", body=None):
        return self.calls.get(path.split("?")[0])


def blob(approval):
    import base64
    import json
    return {"encoding": "base64", "content": base64.b64encode(json.dumps(approval).encode()).decode()}


def run_check(fake):
    from unittest import mock
    with mock.patch.object(g, "api", fake.api):
        return g.check("ROMAGroup/X", 5)[0]


class Posting(unittest.TestCase):
    def test_check_and_sweep_post_the_required_status_only_when_asked(self):
        import io
        from contextlib import redirect_stdout
        from unittest import mock
        fake = FakeGitHub("@@ -1,0 +1,1 @@\n+fn new() {}", "@@ -1,0 +1,1 @@\n+fn old() {}", [])
        # GitHub refuses a description over 140 characters.
        fake.calls["/repos/ROMAGroup/X/pulls/5/files"][0].update(
            filename=f".github/workflows/deploy-{'x' * 150}.yml", additions=1)
        fake.calls["/repos/ROMAGroup/X/pulls"] = [
            {"number": 5, "created_at": "2026-12-12T00:00:00Z", "title": "t"}]
        posted = []

        def api(path, method="GET", body=None):
            if method == "POST":
                posted.append((path, body["context"], body["state"], len(body["description"])))
            return fake.api(path)
        for args in (["check", "--pr", "5"], ["sweep"]):
            for post in ([], ["--post"]):
                posted.clear()
                argv = ["review_gate.py", *args, "--repo", "ROMAGroup/X", *post]
                with mock.patch.object(g, "api", api), mock.patch.object(g.sys, "argv", argv), \
                        mock.patch.dict(g.os.environ, {"GITHUB_STEP_SUMMARY": ""}), \
                        redirect_stdout(io.StringIO()):
                    g.main()
                self.assertEqual(posted, [(f"/repos/ROMAGroup/X/statuses/{HEAD}", "review-gate",
                                           "pending", 140)] if post else [], argv)


class LongListings(unittest.TestCase):
    """GitHub serves 30 entries a page unless asked for more, at most 100."""

    def state(self, repo, files, commits, approvals):
        from unittest import mock
        from urllib.parse import parse_qs, urlsplit
        lists = {f"/repos/{repo}/pulls/5/files": files, f"/repos/{repo}/pulls/5/commits": commits}
        pr = {"head": {"sha": HEAD}, "base": {"ref": "main"}, "changed_files": len(files),
              "commits": len(commits), "body": "https://claude.ai/code/session_author"}

        def api(path, method="GET", body=None):
            url = urlsplit(path)
            if url.path not in lists:
                return pr
            q = parse_qs(url.query)
            size, page = int(q.get("per_page", ["30"])[0]), int(q.get("page", ["1"])[0])
            return lists[url.path][(page - 1) * size:page * size]
        with mock.patch.object(g, "approvals_for", lambda r, n: approvals), \
                mock.patch.object(g, "api", api):
            return g.check(repo, 5, quiet=True)[0]

    def test_a_session_on_the_hundred_and_first_commit_is_an_author(self):
        commits = [{"commit": {"message": "x"}} for _ in range(100)]
        last = {"commit": {"message": "Claude-Session: https://claude.ai/code/session_rev"}}
        files = [{"filename": "src/a.rs", "status": "modified"}]
        self.assertEqual(self.state("ROMAGroup/X", files, commits, [appr()]), "success")
        self.assertEqual(self.state("ROMAGroup/X", files, commits + [last], [appr()]), "pending")

    def test_more_than_a_page_of_records_is_still_records_only(self):
        files = [{"filename": f"reviews/{i}.json", "status": "added"} for i in range(101)]
        self.assertEqual(self.state(g.LEDGER, files, [], []), "success")
        files[-1] = {"filename": "harness/run.py", "status": "added"}
        self.assertEqual(self.state(g.LEDGER, files, [], []), "pending")


class LedgerListing(unittest.TestCase):
    """The ledger holds more than the 1,000 files GitHub's contents API lists
    (reviewer of DevelopmentHandbook #69). A verdict past that must count, and
    a list GitHub cut short must hold the PR rather than read as no verdict."""

    def ledger(self, names, truncated=False):
        fake = FakeGitHub("@@ -1,0 +1,1 @@\n+fn good() {}", "", [])
        fake.calls.pop(f"/repos/{g.LEDGER}/git/blobs/approval")
        fake.calls[f"/repos/{g.LEDGER}/git/trees/HEAD:{g.APPROVALS}"] = {
            "truncated": truncated,
            "tree": [{"path": n, "type": "blob", "sha": f"s{i}"} for i, n in enumerate(names)]}
        return fake

    def test_a_verdict_past_the_first_thousand_files_counts(self):
        names = [f"romagroup-y-{i}-{'c' * 12}.json" for i in range(1500)]
        names.insert(1400, f"romagroup-x-5-{HEAD[:12]}.json")
        fake = self.ledger(names)
        fake.calls[f"/repos/{g.LEDGER}/git/blobs/s1400"] = blob(appr(result="changes-requested"))
        self.assertEqual([a["result"] for a in self.read(fake)], ["changes-requested"])
        self.assertEqual(run_check(fake), "failure")

    def test_a_listed_verdict_that_cannot_be_read_holds_the_pr(self):
        # A pass and a second record for the same head; the second's blob is
        # gone (the API answers 404). It may be changes-requested, so the
        # pass alone must not turn the gate green.
        fake = self.ledger([f"romagroup-x-5-{HEAD[:12]}.json",
                            f"romagroup-x-5-{HEAD[:12]}-later.json"])
        fake.calls[f"/repos/{g.LEDGER}/git/blobs/s0"] = blob(appr())
        self.assertEqual(run_check(fake), "pending")
        with self.assertRaises(g.LedgerIncomplete):
            self.read(fake)

    def test_a_malformed_record_neither_counts_nor_stops_the_gate(self):
        # The author's own pass without notes on what was run, and a file
        # that isn't JSON; a good pass beside them still counts.
        fake = self.ledger([f"romagroup-x-5-{HEAD[:12]}{end}.json" for end in ("", "-b", "-c")])
        fake.calls[f"/repos/{g.LEDGER}/git/blobs/s0"] = blob(own())
        fake.calls[f"/repos/{g.LEDGER}/git/blobs/s1"] = {"content": "b29wcw=="}
        fake.calls[f"/repos/{g.LEDGER}/git/blobs/s2"] = blob(appr(result="lgtm"))
        self.assertEqual(run_check(fake), "pending")
        fake.calls[f"/repos/{g.LEDGER}/git/blobs/s2"] = blob(appr())
        self.assertEqual(run_check(fake), "success")

    def test_a_subfolder_in_the_ledger_is_not_a_record(self):
        # Only files are records: a folder that shares the PR's prefix is
        # skipped, and does not hold the PR as an unreadable record would.
        fake = self.ledger([f"romagroup-x-5-{HEAD[:12]}.json",
                            f"romagroup-x-5-{HEAD[:12]}-old.json"])
        fake.calls[f"/repos/{g.LEDGER}/git/trees/HEAD:{g.APPROVALS}"]["tree"][1]["type"] = "tree"
        fake.calls[f"/repos/{g.LEDGER}/git/blobs/s0"] = blob(appr())
        self.assertEqual(run_check(fake), "success")

    def read(self, fake):
        from unittest import mock
        with mock.patch.object(g, "api", fake.api):
            return g.approvals_for("ROMAGroup/X", 5)

    def test_a_cut_short_listing_holds_the_pr_even_with_a_pass_in_it(self):
        from unittest import mock
        fake = self.ledger([f"romagroup-x-5-{HEAD[:12]}.json"], truncated=True)
        fake.calls[f"/repos/{g.LEDGER}/git/blobs/s0"] = blob(appr())
        posted = []
        real = fake.api

        def api(path, method="GET", body=None):
            if method == "POST":
                posted.append(body)
            return real(path, method, body)
        with mock.patch.object(g, "api", api):
            state, _, _ = g.check("ROMAGroup/X", 5, post=True, quiet=True)
        self.assertEqual(state, "pending")
        self.assertEqual([p["state"] for p in posted], ["pending"])
        self.assertIn("can't read every review record", posted[0]["description"])


MERGE = {"parents": [{"sha": OLD}, {"sha": "c" * 40}]}
MAIN_COMMIT = {"parents": [{"sha": "d" * 40}]}


class MergeKeepsPass(unittest.TestCase):
    def test_a_merge_commit_that_adds_code_needs_another_pass(self):
        # A merge commit can carry any change (an "evil merge", or a merged-in
        # branch whose own commits are merges). The pass at OLD must not hold.
        fake = FakeGitHub("@@ -1,0 +1,2 @@\n+fn good() {}\n+fn backdoor() {}",
                          "@@ -1,0 +1,1 @@\n+fn good() {}", [MERGE])
        self.assertEqual(run_check(fake), "pending")

    def test_a_refusal_lapses_only_when_the_patches_differ(self):
        # check()'s wiring: refused at OLD, the author's own pass on HEAD.
        # Split in two hunks, the same lines are no proven merge of main
        # (merges_only_since says no), so only proven_changed decides.
        old = "@@ -1,2 +1,4 @@\n+fn bad() {}\n fn a() {}\n+fn b() {}"
        for new, want in ((old, "failure"),
                          ("@@ -1 +1,2 @@\n+fn bad() {}\n@@ -9 +9,2 @@\n fn a() {}\n+fn b() {}", "failure"),
                          (old.replace("bad", "good"), "success")):
            fake = FakeGitHub(new, old, [])
            tree = fake.calls[f"/repos/{g.LEDGER}/git/trees/HEAD:{g.APPROVALS}"]["tree"]
            tree.append({"path": f"romagroup-x-5-{HEAD[:12]}-same-session.json", "type": "blob",
                         "sha": "own"})
            fake.calls[f"/repos/{g.LEDGER}/git/blobs/approval"] = blob(
                appr(sha=OLD, result="changes-requested", at=T9))
            fake.calls[f"/repos/{g.LEDGER}/git/blobs/own"] = blob(own(at=T11) | {"notes": "ran it"})
            self.assertEqual(run_check(fake), want, new)

    def test_merging_main_after_main_moved_keeps_the_pass(self):
        # Merging main brings main's own (squash, one-parent) commits into the
        # range; the PR's changes are the same, so the pass holds.
        fake = FakeGitHub("@@ -10,0 +10,1 @@\n+fn good() {}",
                          "@@ -1,0 +1,1 @@\n+fn good() {}", [MAIN_COMMIT, MERGE])
        self.assertEqual(run_check(fake), "success")


    def test_main_editing_a_context_line_keeps_the_pass(self):
        # Main changed a line next to the PR's edit. The patch's unchanged
        # context lines differ, but the PR's own change (+ and - lines) is
        # the same, so the pass holds (SourceControl #40, #43, #45).
        fake = FakeGitHub("@@ -9,3 +9,4 @@\n fn a() {}\n+fn good() {}\n-fn old() {}\n fn b_renamed_on_main() {}",
                          "@@ -1,3 +1,4 @@\n fn a() {}\n+fn good() {}\n-fn old() {}\n fn b() {}",
                          [MAIN_COMMIT, MERGE])
        self.assertEqual(run_check(fake), "success")

    def test_a_merge_that_changes_a_removed_line_needs_another_pass(self):
        fake = FakeGitHub("@@ -1,3 +1,3 @@\n fn a() {}\n+fn good() {}\n-fn check_auth() {}",
                          "@@ -1,3 +1,3 @@\n fn a() {}\n+fn good() {}\n-fn old() {}",
                          [MERGE])
        self.assertEqual(run_check(fake), "pending")

    def test_a_file_without_a_patch_is_compared_by_content(self):
        # A picture, or a file too big for GitHub to show.
        fake = FakeGitHub("", "", [MERGE])
        then = fake.calls[f"/repos/ROMAGroup/X/compare/main...{OLD}"]["files"][0]
        for f in (then, fake.calls["/repos/ROMAGroup/X/pulls/5/files"][0]):
            del f["patch"]
        self.assertEqual(run_check(fake), "pending")
        then["sha"] = "1" * 40
        self.assertEqual(run_check(fake), "success")

    def test_a_list_github_may_have_cut_at_300_files_needs_another_pass(self):
        from unittest import mock
        for n, same in ((299, True), (300, False)):
            files = [{"filename": f"{i}", "patch": "+x"} for i in range(n)]
            with mock.patch.object(g, "api", lambda path: {"files": files}):
                self.assertIs(g.same_changes("ROMAGroup/X", "main", OLD, files), same)


class GitCase(unittest.TestCase):
    """Real repositories: an origin holding main and refs/pull/5/head, and
    the gate's clone of it."""

    def setUp(self):
        import subprocess
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.origin, self.work, self.gate = t / "origin.git", t / "work", t / "gate"
        env = {"GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@studio.example",
               "GIT_COMMITTER_NAME": "a", "GIT_COMMITTER_EMAIL": "a@studio.example",
               "GIT_CONFIG_GLOBAL": str(t / "none"), "GIT_CONFIG_NOSYSTEM": "1",
               "PATH": __import__("os").environ["PATH"]}
        self.env = env

        def run(*a, cwd=None):
            return subprocess.run(["git", *a], cwd=cwd or self.work, env=env, check=True,
                                  capture_output=True, text=True).stdout.strip()
        self.run = run
        run("init", "-q", "--bare", "-b", "main", str(self.origin), cwd=t)
        run("init", "-q", "-b", "main", str(self.work), cwd=t)
        run("remote", "add", "origin", str(self.origin))
        self.write("a.txt", "1\n2\n3\n4\n5\n6\n7\n8\n")
        self.write("b.txt", "b\n")
        self.commit("base")
        run("push", "-q", "origin", "main")
        run("switch", "-q", "-c", "pr")
        self.write("a.txt", "1\n2\nPR\n4\n5\n6\n7\n8\n")
        self.reviewed = self.commit("pr change")
        run("switch", "-q", "main")
        run("clone", "-q", str(self.origin), str(self.gate), cwd=t)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        (self.work / name).write_text(text)

    def commit(self, msg):
        self.run("add", "-A")
        self.run("commit", "-q", "-m", msg)
        return self.run("rev-parse", "HEAD")

    def main_moves(self, name="b.txt", text="b2\n"):
        self.run("switch", "-q", "main")
        self.write(name, text)
        self.commit("main moves")
        self.run("push", "-q", "origin", "main")

    def publish(self):
        head = self.run("rev-parse", "pr")
        self.run("push", "-q", "-f", "origin", f"{head}:refs/pull/5/head")
        return head

    def verdict(self):
        head = self.publish()
        return g.replayed_is_head(str(self.gate), 5, "main", self.reviewed, head)

    def merge_main(self, extra=None):
        self.run("switch", "-q", "pr")
        self.run("merge", "-q", "--no-commit", "main")
        if extra:
            self.write(*extra)
            self.run("add", "-A")
        self.run("commit", "-q", "-m", "merge main")


class Replay(GitCase):
    """replayed_is_head on real repositories."""

    def test_a_pure_main_merge_keeps_the_pass(self):
        self.main_moves()
        self.merge_main()
        self.assertIs(self.verdict(), True)

    def test_main_moving_next_to_the_pr_change_keeps_the_pass(self):
        # main edits a line close to the PR's hunk: the patch's context lines
        # change, which the patch comparison could not tell from new work.
        self.main_moves("a.txt", "MAIN\n2\n3\n4\n5\n6\n7\n8\n")
        self.merge_main()
        self.assertIs(self.verdict(), True)

    def test_an_edit_slipped_into_the_merge_resets(self):
        self.main_moves()
        self.merge_main(extra=("c.txt", "backdoor\n"))
        self.assertIs(self.verdict(), False)

    def test_a_conflict_resolution_resets(self):
        self.main_moves("a.txt", "1\n2\nMAIN\n4\n5\n6\n7\n8\n")
        self.run("switch", "-q", "pr")
        import subprocess
        subprocess.run(["git", "merge", "-q", "main"], cwd=self.work, env=self.env,
                       capture_output=True)
        self.write("a.txt", "1\n2\nPR and MAIN\n4\n5\n6\n7\n8\n")
        self.run("add", "-A")
        self.run("commit", "-q", "-m", "merge main, resolved")
        self.assertIs(self.verdict(), False)

    def test_a_commit_after_the_review_resets(self):
        self.run("switch", "-q", "pr")
        self.write("b.txt", "changed after review\n")
        self.commit("more")
        self.assertIs(self.verdict(), False)

    def test_a_commit_after_the_review_hidden_behind_a_main_merge_resets(self):
        self.run("switch", "-q", "pr")
        self.write("c.txt", "later\n")
        self.commit("more")
        self.main_moves()
        self.merge_main()
        self.assertIs(self.verdict(), False)

    def test_rewritten_history_resets(self):
        self.run("switch", "-q", "pr")
        self.run("commit", "-q", "--amend", "-m", "pr change, amended")
        self.assertIs(self.verdict(), False)

    def test_unchanged_head_holds(self):
        self.assertIs(self.verdict(), True)

    def test_a_git_that_cannot_replay_the_merge_cannot_tell(self):
        # An old git has no `merge-tree --write-tree`: neither 0 nor 1.
        from types import SimpleNamespace
        from unittest import mock
        real = g.git
        self.main_moves()
        self.merge_main()
        with mock.patch.object(g, "git", lambda d, *a: SimpleNamespace(returncode=129, stdout="")
                               if a[0] == "merge-tree" else real(d, *a)):
            self.assertIsNone(self.verdict())

    def test_no_clone_means_the_patch_comparison_decides(self):
        self.assertIsNone(g.replayed_is_head("", 5, "main", self.reviewed, self.reviewed))

    def test_a_head_that_moved_meanwhile_cannot_be_told(self):
        self.publish()
        self.assertIsNone(g.replayed_is_head(str(self.gate), 5, "main", self.reviewed, "f" * 40))


class RefusalHolds(GitCase):
    """Another session refused the PR; the author records its own pass on a
    new head. Unless the PR's own lines changed, the refusal holds (review of
    DevelopmentHandbook #84). merges_only_since runs on real repositories;
    GitHub's compare is played by git diff on them."""

    def files(self, sha):
        out = []
        for name in self.run("diff", "--name-only", f"main...{sha}").splitlines():
            patch = self.run("diff", f"main...{sha}", "--", name)
            out.append({"filename": name, "status": "modified",
                        "patch": patch[patch.index("@@"):]})
        return out

    def state(self, compare=None):
        from unittest import mock
        head = self.publish()
        files = self.files(head)

        def api(path, method="GET", body=None):
            self.assertEqual(path, f"/repos/ROMAGroup/X/compare/main...{self.reviewed}")
            return {"files": self.files(self.reviewed)} if compare is None else compare(files)
        refusal = appr(sha=self.reviewed, reviewer="session_other", result="changes-requested", at=T9)
        with mock.patch.dict(g.os.environ, {"GATE_GIT": str(self.gate)}), \
                mock.patch.object(g, "api", api):
            return g.decide(20, head, [refusal, own(sha=head, at=T11)], AUTH,
                            lambda s: g.merges_only_since("ROMAGroup/X", 5, "main", "main", s, head, files),
                            changed_since=lambda s: g.proven_changed("ROMAGroup/X", "main", s, files))[0]

    def edit(self, text="1\n2\nFIXED\n4\n5\n6\n7\n8\n"):
        self.run("switch", "-q", "pr")
        self.write("a.txt", text)
        self.commit("fix")

    def test_an_amended_message(self):
        self.run("switch", "-q", "pr")
        self.run("commit", "-q", "--amend", "-m", "same change, new message")
        self.assertEqual(self.state(), "failure")

    def test_a_rebase_on_main(self):
        self.main_moves("a.txt", "MAIN\n2\n3\n4\n5\n6\n7\n8\n")
        self.run("switch", "-q", "pr")
        self.run("rebase", "-q", "main")
        self.assertEqual(self.state(), "failure")

    def test_main_merged_in_while_git_cannot_fetch(self):
        self.main_moves()
        self.merge_main()
        self.assertEqual(self.state(), "failure")
        self.run("remote", "set-url", "origin", "/nonexistent", cwd=self.gate)
        self.assertEqual(self.state(), "failure")

    def test_a_real_fix_lets_the_own_pass_count(self):
        self.edit()
        self.assertEqual(self.state(), "success")
        self.main_moves()  # and still once main is merged in on top
        self.merge_main()
        self.assertEqual(self.state(), "success")

    def test_a_fix_in_another_file_or_a_file_dropped_counts(self):
        self.run("switch", "-q", "pr")
        self.write("new.txt", "a test\n")
        self.commit("add the test")
        self.assertEqual(self.state(), "success")

    def test_what_github_cannot_show_proves_nothing(self):
        self.edit()
        for answer in (None, {}, {"files": None}, {"files": []}, {"files": [{"filename": "a.txt"}]},
                       {"files": [{"filename": f"{i}", "patch": "+x"} for i in range(300)]}):
            self.assertEqual(self.state(lambda files: answer), "failure", str(answer)[:60])

    def test_hunks_that_main_split_are_the_same_change(self):
        one = [{"filename": "a", "patch": "@@ -1,3 +1,4 @@\n+x\n a\n b\n+y"}]
        two = [{"filename": "a", "patch": "@@ -1 +1,2 @@\n+x\n a\n@@ -9 +9,2 @@\n b\n+y"}]
        from unittest import mock
        with mock.patch.object(g, "api", lambda path: {"files": one}):
            self.assertFalse(g.proven_changed("ROMAGroup/X", "main", OLD, two))
            self.assertTrue(g.proven_changed("ROMAGroup/X", "main", OLD, [dict(one[0], patch="+z")]))
            many = [dict(one[0], filename=str(i)) for i in range(300)]
            self.assertFalse(g.proven_changed("ROMAGroup/X", "main", OLD, many))


class PassAfterAMerge(GitCase):
    """What may not keep a pass: from the review of #105."""

    def holds(self, base="main", files=()):
        head = self.publish()
        with mock.patch.dict(g.os.environ, {"GATE_GIT": str(self.gate)}):
            return g.merges_only_since(
                "ROMAGroup/X", 5, base, "main", self.reviewed, head, list(files))

    def test_a_pr_moved_to_its_authors_own_branch_keeps_no_pass(self):
        # RG-2: merging that branch brings in code nobody reviewed.
        self.run("switch", "-q", "-c", "mine", "main")
        self.write("c.txt", "backdoor\n")
        self.commit("x")
        self.run("push", "-q", "origin", "mine")
        self.run("switch", "-q", "pr")
        self.run("merge", "-q", "--no-edit", "mine")
        self.assertFalse(self.holds(base="mine"))

    def test_a_merge_with_two_bases_keeps_no_pass(self):
        # RG-1: the head drops what one of the two brought to main.
        for side in ("s1", "s2"):
            self.run("switch", "-q", "-c", side, "main")
            self.write(side + ".txt", side + "\n")
            self.commit(side)
        self.run("switch", "-q", "main")
        for side in ("s1", "s2"):
            self.run("merge", "-q", "--no-ff", "--no-edit", side)
        self.run("push", "-q", "origin", "main")
        for dropped, merged in (("s1", "s2"), ("s2", "s1")):
            with self.subTest(dropped=dropped):
                self.run("switch", "-q", "pr")
                self.run("reset", "-q", "--hard", self.reviewed)
                self.run("merge", "-q", "-s", "ours", "-m", "m", dropped)
                self.run("merge", "-q", "-m", "m2", merged)
                self.assertFalse(self.holds())

    def test_a_clone_that_cannot_fetch_is_no_reason_to_trust_patches(self):
        # RG-3, RG-4
        self.main_moves()
        self.merge_main()
        self.run("remote", "set-url", "origin", "/nonexistent", cwd=self.gate)
        files = [{"filename": "a.txt", "patch": "+x"}]
        with mock.patch.object(g, "api", lambda path: {"files": files}):
            self.assertFalse(self.holds(files=files))


class BotPrWithMainMerged(GitCase):
    """A Dependabot PR somebody pressed "Update branch" on (SourceControl #75,
    Dashboard #49, #50): a merge that only brings main in adds no author.
    Runs check() on real repositories."""

    def gate_state(self, base="main", clone=True, total=None, reviewer="session_rev"):
        """check()'s answer when a bot wrote the first commit, a person's
        account made every other one, and `reviewer` passed the head."""
        from unittest import mock
        head = self.publish()
        ids = self.run("rev-list", "--reverse", "--topo-order", "--parents", f"{base}..{head}")
        commits = []
        for line in ids.splitlines():
            sha, *parents = line.split()
            who = "dependabot[bot]" if sha == self.reviewed else "a-person"
            commits.append({"sha": sha, "parents": [{"sha": p} for p in parents],
                            "commit": {"message": "x"}, "author": {"login": who},
                            "committer": {"login": "web-flow"}})
        pr = {"head": {"sha": head}, "body": "Bumps x.", "user": {"login": "dependabot[bot]"},
              "base": {"ref": base, "repo": {"default_branch": "main"}},
              "changed_files": 1, "commits": total or len(commits)}
        calls = {"/repos/ROMAGroup/X/pulls/5": pr,
                 "/repos/ROMAGroup/X/pulls/5/files": [{"filename": "a.txt", "status": "modified"}],
                 "/repos/ROMAGroup/X/pulls/5/commits": commits}
        with mock.patch.dict(g.os.environ, {"GATE_GIT": str(self.gate) if clone else ""}), \
                mock.patch.object(g, "approvals_for", lambda r, n: [appr(sha=head, reviewer=reviewer)]), \
                mock.patch.object(g, "api", lambda path, method="GET", body=None:
                                  calls.get(path.split("?")[0])):
            return g.check("ROMAGroup/X", 5, quiet=True)[0]

    def other_branch(self):
        self.run("switch", "-q", "-c", "x", "main")
        self.write("evil.txt", "evil\n")
        self.commit("not on main")

    def test_a_clean_merge_of_main_is_nobodys_work(self):
        self.main_moves()
        self.merge_main()
        self.assertEqual(self.gate_state(), "success")
        # And again, after main moved next to the bot's own line.
        self.main_moves("a.txt", "MAIN\n2\n3\n4\n5\n6\n7\n8\n")
        self.merge_main()
        self.assertEqual(self.gate_state(), "success")

    def test_whoever_pressed_update_branch_may_review_it(self):
        self.main_moves()
        self.merge_main()
        self.assertEqual(self.gate_state(reviewer="a-person"), "success")
        self.assertEqual(self.gate_state(reviewer="dependabot[bot]"), "pending")

    def test_an_edit_slipped_into_the_merge_has_an_author(self):
        self.main_moves()
        self.merge_main(extra=("c.txt", "backdoor\n"))
        self.assertEqual(self.gate_state(), "pending")
        # A clean merge on top does not launder it.
        self.main_moves("d.txt", "d\n")
        self.merge_main()
        self.assertEqual(self.gate_state(), "pending")

    def test_a_resolved_conflict_has_an_author(self):
        self.main_moves("a.txt", "1\n2\nMAIN\n4\n5\n6\n7\n8\n")
        self.run("switch", "-q", "pr")
        import subprocess
        subprocess.run(["git", "merge", "-q", "main"], cwd=self.work, env=self.env,
                       capture_output=True)
        self.write("a.txt", "1\n2\nBOTH\n4\n5\n6\n7\n8\n")
        self.commit("merge main, resolved")
        self.assertEqual(self.gate_state(), "pending")
        # The very tree git writes for the conflict, markers and all.
        main = self.run("rev-parse", "main")
        tree = subprocess.run(["git", "merge-tree", "--write-tree", self.reviewed, main],
                              cwd=self.work, env=self.env, capture_output=True,
                              text=True).stdout.split()[0]
        marked = self.run("commit-tree", tree, "-p", self.reviewed, "-p", main, "-m", "merge main")
        self.run("reset", "-q", "--hard", marked)
        self.assertEqual(self.gate_state(), "pending")

    def test_a_merge_that_drops_mains_change_has_an_author(self):
        self.main_moves()
        self.run("switch", "-q", "pr")
        self.run("merge", "-q", "-s", "ours", "-m", "merge main", "main")
        self.assertEqual(self.gate_state(), "pending")

    def test_a_clean_merge_of_another_branch_has_an_author(self):
        self.other_branch()
        self.run("switch", "-q", "pr")
        self.run("merge", "-q", "--no-ff", "-m", "Merge branch 'main'", "x")
        self.assertEqual(self.gate_state(), "pending")

    def test_a_branch_merged_together_with_main_has_an_author(self):
        self.other_branch()
        self.main_moves()
        self.run("switch", "-q", "pr")
        self.run("merge", "-q", "-m", "Merge branch 'main'", "main", "x")  # three parents
        self.assertEqual(self.gate_state(), "pending")
        # Even when its tree is only the merge of the first two.
        tree = self.run("merge-tree", "--write-tree", self.reviewed, "main")
        three = self.run("commit-tree", tree, "-p", self.reviewed, "-p", "main", "-p", "x", "-m", "m")
        self.run("reset", "-q", "--hard", three)
        self.publish()
        listed = [{"sha": three, "parents": [{}, {}, {}]}]
        self.assertEqual(g.main_merges(str(self.gate), 5, "main", "main", three, listed), set())

    def test_a_merge_built_with_main_first_has_an_author(self):
        # Main first and the other side second: the second is not on main.
        self.main_moves()
        self.run("switch", "-q", "pr")
        main = self.run("rev-parse", "main")
        tree = self.run("merge-tree", "--write-tree", "pr", "main")
        swapped = self.run("commit-tree", tree, "-p", main, "-p", self.reviewed, "-m", "merge")
        self.run("reset", "-q", "--hard", swapped)
        self.assertEqual(self.gate_state(), "pending")

    def test_a_plain_commit_has_an_author(self):
        self.run("switch", "-q", "pr")
        self.write("c.txt", "more\n")
        self.commit("more")
        self.main_moves()
        self.merge_main()
        self.assertEqual(self.gate_state(), "pending")

    def test_a_merge_driver_the_pr_picks_does_not_hide_a_conflict(self):
        # With `a.txt merge=union` the conflict would merge "cleanly".
        self.run("switch", "-q", "pr")
        self.write(".gitattributes", "a.txt merge=union\n")
        self.run("add", "-A")
        self.run("commit", "-q", "--amend", "-m", "bot bump")
        self.reviewed = self.run("rev-parse", "HEAD")
        self.main_moves("a.txt", "1\n2\nMAIN\n4\n5\n6\n7\n8\n")
        self.merge_main()
        self.run("push", "-q", "origin", "pr")
        self.run("checkout", "-q", "-B", "pr", "origin/pr", cwd=self.gate_with_pr())
        self.assertEqual(self.gate_state(), "pending")

    def gate_with_pr(self):
        self.run("fetch", "-q", "origin", "pr:refs/remotes/origin/pr", cwd=self.gate)
        return self.gate

    def test_a_retargeted_base_is_not_main(self):
        # Judged against a branch its author made, anything would be "main".
        self.other_branch()
        self.run("push", "-q", "origin", "x")
        self.run("switch", "-q", "pr")
        self.run("merge", "-q", "--no-ff", "-m", "merge base", "x")
        self.assertEqual(self.gate_state(base="x"), "pending")

    def test_what_git_or_github_cannot_show_waits(self):
        self.main_moves()
        self.merge_main()
        self.assertEqual(self.gate_state(clone=False), "pending")
        self.assertEqual(self.gate_state(total=251), "pending")  # listing cut at 250
        self.assertEqual(self.gate_state(), "success")

    def test_a_head_that_moved_meanwhile_waits(self):
        self.main_moves()
        self.merge_main()
        old = self.publish()
        merge = {"sha": old, "parents": [{"sha": "1"}, {"sha": "2"}]}
        self.assertEqual(g.main_merges(str(self.gate), 5, "main", "main", old, [merge]), {old})
        self.write("later.txt", "x\n")
        self.commit("later")
        self.publish()
        self.assertEqual(g.main_merges(str(self.gate), 5, "main", "main", old, [merge]), set())


class Sweep(unittest.TestCase):
    def test_one_failing_pr_does_not_stop_the_sweep(self):
        # A transient API error or a malformed approval for one PR must not
        # leave every later PR's status stale (a stale green included).
        from unittest import mock
        prs = [{"number": n, "created_at": "2026-12-12T00:00:00Z", "title": "t"} for n in (1, 2)]
        seen = []

        def check(repo, n, post=False):
            seen.append(n)
            if n == 1:
                raise OSError("rate limited")
            return "pending", 900, None

        with mock.patch.object(g, "pages", lambda path: prs), mock.patch.object(g, "check", check):
            with self.assertRaises(SystemExit):
                g.waiting(["ROMAGroup/X"], post=True)
        self.assertEqual(seen, [1, 2])


class Queue(unittest.TestCase):
    def test_the_queue_as_json_lists_only_waiting_prs_and_nothing_else(self):
        # Reviewers' watches read this: it must be one JSON value, oldest first.
        import io
        import json
        from contextlib import redirect_stdout
        from unittest import mock
        prs = [{"number": n, "created_at": f"2026-12-12T0{n}:00:00Z", "title": f"t{n}"}
               for n in (1, 2, 3)]

        def check(repo, n, post=False, quiet=False):
            print("noise", file=g.sys.stderr if quiet else g.sys.stdout)
            return ("success" if n == 2 else "pending"), 900, None

        buf = io.StringIO()
        with mock.patch.object(g, "pages", lambda path: prs), \
                mock.patch.object(g, "check", check), redirect_stdout(buf):
            g.waiting(["ROMAGroup/X"], as_json=True)
        q = json.loads(buf.getvalue())
        self.assertEqual([e["pr"] for e in q], [1, 3])
        self.assertEqual(q[0]["url"], "https://github.com/ROMAGroup/X/pull/1")


class Workflows(unittest.TestCase):
    def test_the_gate_never_runs_the_prs_own_copy(self):
        # actions/checkout of the repo that triggered the run defaults to the
        # PR's merge ref, so without `ref: main` a handbook PR is judged by its
        # own tools/review_gate.py; `uses: ./...` likewise runs the PR's copy.
        wf = Path(__file__).resolve().parent.parent / ".github" / "workflows"
        text = (wf / "review-gate.yml").read_text(encoding="utf-8")
        self.assertRegex(text, r"repository: ROMAGroup/DevelopmentHandbook\n\s+ref: main\n")
        self.assertIn("uses: ROMAGroup/DevelopmentHandbook/.github/workflows/review-gate.yml@main",
                      (wf / "gate.yml").read_text(encoding="utf-8"))

    def test_the_gate_gets_a_read_only_clone_to_replay_with(self):
        wf = Path(__file__).resolve().parent.parent / ".github" / "workflows"
        text = (wf / "review-gate.yml").read_text(encoding="utf-8")
        self.assertRegex(text, r"path: target\n\s+fetch-depth: 0\n\s+persist-credentials: false\n")
        self.assertIn("GATE_GIT: target", text)


if __name__ == "__main__":
    unittest.main()
