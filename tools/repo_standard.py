"""Checks a ROMA repo against standards/repos.md.

    python3 tools/repo_standard.py [REPO_DIR]

REPO_DIR defaults to the current directory. Checks that:
- every file in the "Every ROMA repo has" table exists,
- `.github/workflows/ci.yml` (or another workflow) exists once the repo has code,
- CLAUDE.md and GEMINI.md only import AGENTS.md,
- AGENTS.md stays under AGENTS_MAX_BYTES, because every agent loads all of it
  on every task (standards/speed.md),
- every workflow that runs its own jobs on pull requests ends with the shared
  ci-budget job, so slow CI fails instead of going unnoticed,
- every relative link in a Markdown file points to a file that exists,
- no Markdown file names a team member (PEOPLE): docs name roles such as
  "the studio lead". Only a root `team.md` (About's roster) may name people,
- workflows and committed files pass the checks in security_checks.py.

Vendored and generated folders are skipped. Standard library only, so every
repo's CI can run it without installing anything (see
.github/workflows/repo-standard.yml).
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from security_checks import security_errors  # noqa: E402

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


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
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

    for e in errors:
        print(f"FAIL {e}")
    print(f"{'FAILED' if errors else 'OK'}: {root.name}, {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
