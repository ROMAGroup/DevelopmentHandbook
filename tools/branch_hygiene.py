"""Lists branches that have no open pull request, and whether `main` already
holds their changes (standards/git.md#branch-hygiene).

    python3 tools/branch_hygiene.py --git <checkout> [--repo owner/repo]

<checkout> is a clone of the repository; its `origin` is fetched first.
With --repo, branches with an open pull request are left out (asks GitHub
through `gh api`, or GITHUB_TOKEN). Read-only: it deletes nothing.

For each branch it prints one of:
  in-main     main has its commits: the branch is merged in, each commit
              was cherry-picked, its whole change was squash-merged as one
              commit, or merging it into main would change nothing
  not-in-main none of those holds. Files listed with how many changed
              lines main does not match (added lines main lacks, removed
              lines main still has); a hint, not a proof
  unknown     git or GitHub failed for it; the reason follows
Only `in-main` is safe to delete. It compares commits by exact patch ID
(spaces count) and where each change sits, never by how similar the text
looks. When unsure it says not-in-main or unknown: it keeps a branch
rather than lose one.
Exit 0 always; it reports, the person or agent acting decides.
Standard library and git only.
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.request


def git(repo: str, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    # surrogateescape keeps any bytes (Latin-1 text, a picture) exactly as
    # they are, so patch IDs see the real change and nothing fails to decode.
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="surrogateescape", input=stdin)


def patch_ids(repo: str, log: str) -> set[str]:
    """One key per commit in `git log -p --format='commit %H'` output: its
    exact patch ID (spaces count) and where each hunk sits. Patch IDs alone
    ignore line numbers, so the same edit to another copy of a repeated
    block would match. A pick onto lines main has since moved then reads
    as not merged, which only keeps a branch."""
    ids = {}
    for line in git(repo, "patch-id", "--verbatim", stdin=log).stdout.splitlines():
        if line.strip():
            pid, commit = line.split()
            ids[commit] = pid
    where: dict[str, list[str]] = {}
    commit = None
    for line in log.splitlines():
        if line.startswith("commit "):
            commit = line.split()[1]
            where[commit] = []
        elif commit and line.startswith("@@ "):
            where[commit].append(line.split(" @@", 1)[0])
    return {pid + "|" + ";".join(where.get(c, [])) for c, pid in ids.items()}


def commit_patch_ids(repo: str, rev_range: str) -> set[str]:
    log = git(repo, "log", "-p", "--no-merges", "--no-renames", "--format=commit %H", rev_range)
    return patch_ids(repo, log.stdout)


def in_main(repo: str, main: str, branch: str, base: str) -> bool:
    if git(repo, "merge-base", "--is-ancestor", branch, main).returncode == 0:
        return True
    ours = commit_patch_ids(repo, f"{base}..{main}")
    theirs = commit_patch_ids(repo, f"{base}..{branch}")
    if theirs and theirs <= ours:
        return True  # each commit cherry-picked
    whole = git(repo, "diff", "--no-renames", base, branch).stdout
    if whole and patch_ids(repo, f"commit {'0' * 40}\n{whole}") & ours:
        return True  # squash-merged as one commit
    merged = git(repo, "merge-tree", "--write-tree", main, branch)
    tree = git(repo, "rev-parse", f"{main}^{{tree}}").stdout.strip()
    return merged.returncode == 0 and merged.stdout.split("\n", 1)[0].strip() == tree


def unmatched(repo: str, main: str, base: str, branch: str) -> dict[str, int]:
    """Per file: lines the branch adds that main lacks, plus lines it removes
    that main still has. Compared after trailing spaces only, so indentation
    counts."""
    names = git(repo, "diff", "--name-only", "--no-renames", base, branch).stdout.split("\n")
    counts: dict[str, int] = {}
    for path in [n for n in names if n]:
        diff = git(repo, "diff", "--no-renames", "-U0", base, branch, "--", path).stdout
        have = git(repo, "show", f"{main}:{path}")
        held = {line.rstrip() for line in have.stdout.splitlines()} if have.returncode == 0 else set()
        n = 0
        for line in diff.splitlines():
            if line.startswith(("+++", "---")):
                continue
            if line.startswith("+") and line[1:].rstrip() not in held:
                n += 1
            elif line.startswith("-") and line[1:].rstrip() in held:
                n += 1
        counts[path] = n
    return {p: n for p, n in counts.items() if n} or counts


def classify(repo: str, main: str, branch: str) -> tuple[str, dict[str, int]]:
    """`in-main` with no files, or `not-in-main` with per-file hints."""
    base = git(repo, "merge-base", main, branch).stdout.strip()
    if not base:
        raise RuntimeError(f"{branch} shares no history with {main}")
    if in_main(repo, main, branch, base):
        return ("in-main", {})
    return ("not-in-main", unmatched(repo, main, base, branch))


def remote_branches(repo: str, main: str) -> list[str]:
    out = git(repo, "for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/").stdout
    names = [n.removeprefix("origin/") for n in out.split()]
    return sorted(n for n in names if n not in ("HEAD", "origin", main.removeprefix("origin/")))


def get_json(path: str):
    try:
        out = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True).stdout
        return json.loads(out)
    except (OSError, subprocess.CalledProcessError):
        req = urllib.request.Request(f"https://api.github.com/{path}")
        token = os.environ.get("GITHUB_TOKEN", "")
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)


def open_pr_heads(slug: str) -> set[str]:
    """Head branches of open PRs from this repository itself; a fork's
    branch of the same name is another branch."""
    heads: set[str] = set()
    for page in range(1, 51):
        pulls = get_json(f"repos/{slug}/pulls?state=open&per_page=100&page={page}")
        for p in pulls:
            repo = p["head"]["repo"]
            if repo and repo["full_name"].lower() == slug.lower():
                heads.add(p["head"]["ref"])
        if len(pulls) < 100:
            break
    return heads


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--git", required=True, help="path to a clone of the repository")
    ap.add_argument("--repo", help="owner/repo, to leave out branches with an open PR")
    ap.add_argument("--main", default="main")
    a = ap.parse_args(argv)
    fetched = git(a.git, "fetch", "--quiet", "--prune", "origin")
    if fetched.returncode != 0:
        print(f"unknown      fetch failed: {fetched.stderr.strip()}")
        return 0
    main_ref = f"origin/{a.main}"
    skip: set[str] = set()
    if a.repo:
        try:
            skip = open_pr_heads(a.repo)
        except Exception as e:  # noqa: BLE001 - report, never crash
            print(f"unknown      open PRs not read ({e}); none left out, check them by hand")
    for b in remote_branches(a.git, main_ref):
        if b in skip:
            continue
        try:
            status, files = classify(a.git, main_ref, f"origin/{b}")
        except Exception as e:  # noqa: BLE001
            print(f"{'unknown':12} {b}: {e}")
            continue
        print(f"{status:12} {b}")
        for path, n in list(files.items())[:20]:
            print(f"             {path}: {n} changed lines main does not match")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
