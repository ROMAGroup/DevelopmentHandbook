"""Squash-merge a PR only when every rule for merging holds.
See standards/code-review.md#merging and standards/review-before-merge.md.

    python3 tools/merge_pr.py --repo ROMAGroup/X --pr 12 [--dry-run]

The only way an agent merges. GitHub does not stop a wrong merge by itself:
agents act as an admin account, which most repos' branch rules let past
(AgentEvals #291 merged while behind `main`, 2026-12-21), and some repos
have no rules. Refuses (exit 1, saying why) unless:
- the PR is open, not a draft, and its head contains the base branch's
  current tip (merge `main` in first);
- every check run on the head has finished with success, neutral or
  skipped, every check the base branch requires is there (a check that
  hasn't started yet is not a pass), and at least one of the repo's own
  workflow checks succeeded: `[skip ci]`, or a repo with no required
  checks, leaves only the gate's job and other Apps' notes;
- every commit status on the head is `success`, `review-gate` included.
  The gate's job finishing green is not enough: it posts the status
  `review-gate`, which stays `pending` until a review of the head is
  recorded as a pass. Two PRs were once merged on a green job and a
  pending status (SourceControl #32 and #33, 2026-12-12); this tool exists
  so that cannot happen again;
- the gate says yes when asked again now, from the records in AgentEvals: a
  refusal recorded after the status went green doesn't change the status
  until something runs the gate.
Then it squash-merges and deletes the branch. Uses `gh api`; standard
library only.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import review_gate  # noqa: E402

OK_CONCLUSIONS = {"success", "neutral", "skipped"}


def blockers(pr: dict, checks: list, statuses: list, behind_by: int, required=()) -> list:
    """Every reason this PR may not merge now; empty means it may."""
    out = []
    if pr.get("state") != "open":
        out.append(f"the PR is {pr.get('state')}")
    if pr.get("draft"):
        out.append("the PR is a draft")
    if behind_by > 0:
        out.append(f"the head is {behind_by} commit(s) behind the base: merge it in and re-run the checks")
    if not any(c.get("conclusion") == "success" and (c.get("app") or {}).get("slug") == "github-actions"
               and "review-gate" not in (c.get("name") or "") for c in checks):
        out.append("none of the repo's own checks has passed on the head")
    for c in checks:
        if c.get("status") != "completed":
            out.append(f"check {c.get('name')} is {c.get('status')}")
        elif c.get("conclusion") not in OK_CONCLUSIONS:
            out.append(f"check {c.get('name')} ended {c.get('conclusion')}")
    if not any(s.get("context") == "review-gate" for s in statuses):
        out.append("no review-gate status on the head yet")
    seen = {c.get("name") for c in checks} | {s.get("context") for s in statuses}
    out += [f"required check {name} has not started" for name in required
            if name not in seen and name != "review-gate"]
    for s in statuses:
        if s.get("state") != "success":
            desc = s.get("description") or ""
            out.append(f"status {s.get('context')} is {s.get('state')}: {desc}".rstrip(": "))
    return out


def latest_statuses(raw: list) -> list:
    """The newest status per context (the API lists every one ever set).
    Ties on the timestamp (one-second resolution) go to the higher id."""
    seen = {}
    for s in sorted(raw, key=lambda s: (s.get("updated_at") or s.get("created_at") or "",
                                        s.get("id") or 0)):
        seen[s.get("context")] = s
    return list(seen.values())


def gh(*args: str) -> object:
    out = subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True)
    return json.loads(out.stdout) if out.stdout.strip() else None


def gate_now(repo: str, n: int) -> str:
    """The gate's state decided again now, posting nothing; it prints why to
    stderr. It needs a clone to replay merges of main, as its workflow has."""
    def api(path, method="GET", body=None):
        if method != "GET":
            raise ValueError("read only")
        out = subprocess.run(["gh", "api", path.lstrip("/")], capture_output=True, text=True)
        if out.returncode != 0:
            if "HTTP 404" in out.stderr:
                return None
            raise subprocess.CalledProcessError(out.returncode, "gh api", out.stdout, out.stderr)
        return json.loads(out.stdout)

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "clone", "-q", "--bare", f"https://github.com/{repo}", tmp], check=True)
        old_api, old_git = review_gate.api, os.environ.get("GATE_GIT")
        review_gate.api, os.environ["GATE_GIT"] = api, tmp
        try:
            return review_gate.check(repo, n, quiet=True)[0]
        finally:
            review_gate.api = old_api
            os.environ.pop("GATE_GIT")
            if old_git is not None:
                os.environ["GATE_GIT"] = old_git


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--pr", required=True, type=int)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    pr = gh(f"repos/{a.repo}/pulls/{a.pr}")
    head = pr["head"]["sha"]
    checks = gh(f"repos/{a.repo}/commits/{head}/check-runs?per_page=100")["check_runs"]
    statuses = latest_statuses(gh(f"repos/{a.repo}/commits/{head}/statuses?per_page=100"))
    cmp = gh(f"repos/{a.repo}/compare/{pr['base']['ref']}...{head}")
    branch = gh(f"repos/{a.repo}/branches/{pr['base']['ref']}")
    rules = (branch.get("protection") or {}).get("required_status_checks") or {}
    why = blockers(pr, checks, statuses, int(cmp["behind_by"]), rules.get("contexts") or [])
    if not why:
        state = gate_now(a.repo, a.pr)
        if state != "success":
            why = [f"review-gate, asked again now, is {state} (the reason is above)"]
    if why:
        print(f"not merging {a.repo}#{a.pr}:")
        for w in why:
            print(f"  - {w}")
        return 1
    if a.dry_run:
        print(f"{a.repo}#{a.pr} may merge (dry run)")
        return 0
    gh("-X", "PUT", f"repos/{a.repo}/pulls/{a.pr}/merge", "-f", "merge_method=squash", "-f", f"sha={head}")
    head_repo = ((pr["head"].get("repo") or {}).get("full_name") or "").lower()
    if head_repo == a.repo.lower():  # a fork's branch is not ours to delete
        try:
            gh("-X", "DELETE", f"repos/{a.repo}/git/refs/heads/{pr['head']['ref']}")
        except subprocess.CalledProcessError:
            pass  # already deleted by the repository setting, or not allowed here
    print(f"merged {a.repo}#{a.pr} (squash) at {head[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
