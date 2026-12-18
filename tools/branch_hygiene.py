"""Lists branches that have no open pull request, and whether `main` already
holds their changes (standards/git.md#branch-hygiene).

    python3 tools/branch_hygiene.py --git <checkout> [--repo owner/repo]

<checkout> is a clone of the repository; its `origin` is fetched first.
With --repo, branches with an open pull request are left out (asks GitHub
through `gh api`, or GITHUB_TOKEN). Read-only: it deletes nothing.

For each branch it prints one of:
  in-main     every line it adds is in main already (squash-merged, even
              if edited since): safe to delete
  not-in-main some added lines are not in main, counted by file: carry them
              over, or confirm main does the same another way, first
Deleted lines and files are not compared; a branch that only deletes shows
as in-main.
Exit 0 always; it reports, the person or agent acting decides.
Standard library and git only.
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.request


def git(repo: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)


def classify(repo: str, main: str, branch: str) -> tuple[str, dict[str, int]]:
    """How `branch` stands against `main`: `in-main` when every line it adds
    is already in main's copy of that file (a squash merge, even one edited
    since), else `not-in-main` with how many added lines each file lacks."""
    base = git(repo, "merge-base", main, branch).stdout.strip()
    if not base:
        raise RuntimeError(f"{branch} shares no history with {main}")
    names = git(repo, "diff", "--name-only", "--no-renames", "--diff-filter=AM", base, branch)
    missing: dict[str, int] = {}
    for path in [n for n in names.stdout.splitlines() if n]:
        added = git(repo, "diff", "--no-renames", "-U0", base, branch, "--", path).stdout
        lines = {
            line[1:].strip()
            for line in added.splitlines()
            if line.startswith("+") and not line.startswith("+++") and line[1:].strip()
        }
        have = git(repo, "show", f"{main}:{path}")
        held = {line.strip() for line in have.stdout.splitlines()} if have.returncode == 0 else set()
        lacking = len(lines - held)
        if lacking:
            missing[path] = lacking
    return ("not-in-main", missing) if missing else ("in-main", {})


def remote_branches(repo: str, main: str) -> list[str]:
    out = git(repo, "for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/").stdout
    names = [n.removeprefix("origin/") for n in out.split()]
    return sorted(n for n in names if n not in ("HEAD", "origin", main.removeprefix("origin/")))


def open_pr_heads(slug: str) -> set[str]:
    path = f"repos/{slug}/pulls?state=open&per_page=100"
    try:
        out = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True).stdout
        pulls = json.loads(out)
    except (OSError, subprocess.CalledProcessError):
        token = os.environ.get("GITHUB_TOKEN", "")
        req = urllib.request.Request(f"https://api.github.com/{path}")
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=30) as r:
            pulls = json.load(r)
    return {p["head"]["ref"] for p in pulls if p["head"]["repo"] and p["head"]["repo"]["full_name"].lower() == slug.lower()}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--git", required=True, help="path to a clone of the repository")
    ap.add_argument("--repo", help="owner/repo, to leave out branches with an open PR")
    ap.add_argument("--main", default="main")
    a = ap.parse_args(argv)
    git(a.git, "fetch", "--quiet", "--prune", "origin")
    main_ref = f"origin/{a.main}"
    skip = open_pr_heads(a.repo) if a.repo else set()
    for b in remote_branches(a.git, main_ref):
        if b in skip:
            continue
        status, missing = classify(a.git, main_ref, f"origin/{b}")
        print(f"{status:12} {b}")
        for path, n in list(missing.items())[:20]:
            print(f"             {path}: {n} added lines not in main")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
