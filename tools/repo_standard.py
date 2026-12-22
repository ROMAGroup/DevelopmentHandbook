"""Checks a ROMA repo against standards/repos.md.

    python3 tools/repo_standard.py [REPO_DIR] [--org DIR]

REPO_DIR defaults to the current directory. DIR holds checkouts of other ROMA
repos, one folder per repo, named after it; this handbook is always known.
Checks that:
- every file in the "Every ROMA repo has" table exists,
- `.github/workflows/ci.yml` (or another workflow) exists once the repo has code,
- CLAUDE.md and GEMINI.md only import AGENTS.md,
- AGENTS.md stays under AGENTS_MAX_BYTES, because every agent loads all of it
  on every task (standards/speed.md),
- every workflow that runs its own jobs on pull requests ends with the shared
  ci-budget job, so slow CI fails instead of going unnoticed,
- every relative link in a Markdown file points to a file that exists,
- every link to a file on another ROMA repo's `main` points to a file, and a
  heading, that exists there (only repos found in DIR, and this handbook),
- no Markdown file names a team member (PEOPLE): docs name roles such as
  "the studio lead". Only a root `team.md` (About's roster) may name people,
- workflows and committed files pass the checks in security_checks.py.

Vendored and generated folders are skipped. Standard library only, so every
repo's CI can run it without installing anything (see
.github/workflows/repo-standard.yml).
"""

import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from security_checks import security_errors  # noqa: E402

HANDBOOK = Path(__file__).resolve().parent.parent
REQUIRED = [
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "LICENSE",
    ".gitignore",
    ".github/pull_request_template.md",
]
CLAUDE = "@AGENTS.md\n"
GEMINI = "<!-- Do not edit. All agent instructions live in AGENTS.md. -->\n@./AGENTS.md\n"
AGENTS_MAX_BYTES = 10_000
SKIP = {".git", ".claude", "node_modules", "target", "dist", "__pycache__", ".venv"}
CODE = {".rs", ".py", ".ts", ".tsx", ".js", ".mjs", ".go", ".c", ".cpp", ".h", ".cs"}
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
# A file or folder on another ROMA repo's main, however it is written: an
# inline link, a bare address, `<...>` or a `[name]: ...` line.
ORG_LINK = re.compile(
    r"https://github\.com/ROMAGroup/([\w.-]+)/(?:blob|tree)/main(?![\w-])(?:/([^\s)\]<>\"'`|#?]*))?(?:\?[^\s)\]<>\"'`|#]*)?(?:#([\w%.-]+))?",
    re.I,
)
# First names of team members. Who is on the team lives in Dashboard's people
# directory, which CI must never read (it is live data), so the list is kept
# here by hand: add a name when someone joins.
PEOPLE = ("Pranav",)
ROSTER = "team.md"


def files(root: Path, suffixes: set[str] | None = None) -> list[Path]:
    out = []
    for p in root.rglob("*"):
        rel = p.relative_to(root).parts
        if any(part in SKIP for part in rel) or not p.is_file():
            continue
        if suffixes is None or p.suffix in suffixes:
            out.append(p)
    return sorted(out)


def context_errors(root: Path) -> list[str]:
    path = root / "AGENTS.md"
    size = len(path.read_bytes()) if path.is_file() else 0
    if size <= AGENTS_MAX_BYTES:
        return []
    return [
        f"AGENTS.md is {size} bytes, over the {AGENTS_MAX_BYTES} budget. Every agent "
        f"loads all of it on every task: move detail into a linked page."
    ]


def people_named(text: str) -> list[str]:
    """Team members a text names, as whole words, ignoring case, or as the
    start of a CamelCase handle such as a GitHub login (NameSurname)."""
    return [p for p in PEOPLE if re.search(rf"(?i:\b{re.escape(p)})(?![a-z0-9_])", text)]


def people_errors(root: Path) -> list[str]:
    errors = []
    for md in files(root, {".md"}):
        rel = md.relative_to(root).as_posix()
        if rel == ROSTER:
            continue
        for person in people_named(md.read_text(encoding="utf-8")):
            errors.append(
                f"{rel}: names {person}. Name the role (the studio lead, the owner), "
                f"not the person (DevelopmentHandbook standards/decisions.md)"
            )
    return errors


def budget_errors(root: Path) -> list[str]:
    errors = []
    for wf in sorted((root / ".github" / "workflows").glob("*.y*ml")):
        text = wf.read_text(encoding="utf-8")
        # `pull_request:` key, `- pull_request` item, or inline `on: [push, pull_request]`.
        on_prs = re.search(
            r"^\s*(?:-\s*)?[\"']?pull_request[\"']?\s*(?::|$)|^[\"']?on[\"']?\s*:.*\bpull_request\b",
            text, re.M)
        own_jobs = re.search(r"^\s*runs-on\s*:", text, re.M)
        # The job itself, not a comment that mentions it.
        has_budget = re.search(r"^\s*uses:\s*[\"']?\S*/ci-budget\.yml", text, re.M)
        if on_prs and own_jobs and not has_budget:
            errors.append(
                f".github/workflows/{wf.name} runs jobs on pull requests without the "
                f"ci-budget job (DevelopmentHandbook standards/ci.md)"
            )
    return errors


def gate_errors(root: Path) -> list[str]:
    """Every repo runs the review gate (standards/review-before-merge.md)."""
    for wf in (root / ".github" / "workflows").glob("*.y*ml"):
        if re.search(r"^\s*uses:\s*[\"']?\S*/review-gate(-app)?\.yml", wf.read_text(encoding="utf-8"), re.M):
            return []
    return ["no workflow runs the review gate: copy DevelopmentHandbook "
            "templates/workflows/review-gate.yml to .github/workflows/review-gate.yml"]


def slug(heading: str) -> str:
    """GitHub's heading anchor: lowercase, drop punctuation, spaces to hyphens."""
    s = re.sub(r"\s+#+\s*$", "", heading)  # `## Notes ##`
    s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)  # a link counts as its text
    s = re.sub(r"[^\w\- ]", "", s.strip().lower())
    return s.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    """Every heading anchor of a Markdown file. GitHub numbers a repeated
    heading: `notes`, then `notes-1`."""
    text = FENCE.sub("", path.read_text(encoding="utf-8"))
    seen: dict[str, int] = {}
    out = set()
    for heading in re.findall(r"^#+\s+(.+)$", text, re.M):
        s = slug(heading)
        n = seen.get(s, 0)
        seen[s] = n + 1
        out.add(f"{s}-{n}" if n else s)
    return out


def org_repos(org: Path | None, root: Path, name: str) -> dict[str, Path]:
    """Checkouts to follow links into, by repo name in lower case. The repo
    being checked, `name` at `root`, stands for itself: a page it adds and
    links to is not on its main yet."""
    found = {"developmenthandbook": HANDBOOK} if (HANDBOOK / "AGENTS.md").is_file() else {}
    for d in sorted(org.iterdir()) if org else []:
        if d.is_dir():
            found[d.name.lower()] = d
    return found | {name.lower(): root}


def org_link_errors(root: Path, repos: dict[str, Path]) -> tuple[list[str], int, int]:
    """Broken links into other ROMA repos, how many were followed, and how
    many were not because their repo is not checked out here."""
    errors, followed, skipped = [], 0, 0
    for md in files(root, {".md"}):
        text = FENCE.sub("", md.read_text(encoding="utf-8"))
        for m in ORG_LINK.finditer(text):
            repo = repos.get(m[1].lower())
            if repo is None:
                skipped += 1
                continue
            followed += 1
            path, anchor = m[2] or "", m[3] or ""
            if not text[:m.start()].endswith(("](", "<")):
                # The text around a bare address is not part of it: a full
                # stop, or the end of `**bold**`, `_italics_`, `~~this~~`.
                path, anchor = path.rstrip(".,;:!*_~"), anchor.rstrip("._")
            path = unquote(path)
            dest = repo / path
            where = f"{md.relative_to(root).as_posix()}: link to {m[1]} {path}"
            if not dest.exists() or repo.resolve() not in (dest.resolve(), *dest.resolve().parents):
                errors.append(f"{where}: no such file on its main")
            elif re.fullmatch(r"L\d+(C\d+)?(-L\d+(C\d+)?)?", anchor):
                pass  # a line, not a heading
            elif anchor and dest.suffix == ".md" and unquote(anchor).lower() not in anchors(dest):
                errors.append(f"{where}#{anchor}: no such heading")
    return errors, followed, skipped


def main() -> int:
    args = argparse.ArgumentParser(description="Checks a ROMA repo against standards/repos.md.")
    args.add_argument("repo", nargs="?", default=".", type=Path)
    args.add_argument("--org", type=Path, help="folder with checkouts of other ROMA repos")
    a = args.parse_args()
    root = a.repo.resolve()
    if a.org and not a.org.is_dir():
        args.error(f"--org {a.org}: no such folder")
    errors: list[str] = []

    for name in REQUIRED:
        if not (root / name).is_file():
            errors.append(f"missing {name}")

    for name, expected in (("CLAUDE.md", CLAUDE), ("GEMINI.md", GEMINI)):
        path = root / name
        if path.is_file() and path.read_text(encoding="utf-8").replace("\r\n", "\n") != expected:
            errors.append(f"{name} must contain exactly {expected!r}")

    errors += context_errors(root)
    errors += budget_errors(root)
    errors += gate_errors(root)
    errors += people_errors(root)
    errors += security_errors(root)

    has_code = bool(files(root, CODE))
    workflows = root / ".github" / "workflows"
    if has_code and not any(workflows.glob("*.yml")):
        errors.append("repo has code but no CI workflow in .github/workflows/")

    for md in files(root, {".md"}):
        text = FENCE.sub("", md.read_text(encoding="utf-8"))
        for target in LINK.findall(text):
            if re.match(r"^[a-zA-Z][a-zA-Z+.-]*:", target) or target.startswith(("#", "/")):
                continue
            path_part = target.split("#", 1)[0]
            if path_part and not (md.parent / path_part).exists():
                errors.append(f"{md.relative_to(root).as_posix()}: broken link {target}")

    name = os.environ.get("GITHUB_REPOSITORY", root.name).rpartition("/")[2]
    broken, followed, skipped = org_link_errors(root, org_repos(a.org, root, name))
    errors += broken

    for e in errors:
        print(f"FAIL {e}")
    print(f"Links into other ROMA repos: {followed} followed, {skipped} not (repo not checked out here).")
    print(f"{'FAILED' if errors else 'OK'}: {root.name}, {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
