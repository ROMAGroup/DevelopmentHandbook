"""Checks the handbook. Run from anywhere: python3 tools/check.py

- Every relative link in a Markdown file points to a file or folder that
  exists, and every #anchor to a local Markdown file matches a heading.
- Every page in standards/ and areas/ is linked from AGENTS.md, and the two
  standing processes in improvement/ each have a row in its table.
- CLAUDE.md and GEMINI.md only import AGENTS.md.
- Every page in standards/, areas/ and humans/ stays under PAGE_MAX_BYTES, so reading
  the pages for a task stays cheap (standards/speed.md).
- The human section stays apart: no agent page (AGENTS.md, standards/,
  areas/, improvement/, templates/) links into humans/, and every page in
  humans/ is linked from humans/README.md.
- No page names a team member: the handbook is written for the whole team
  and names roles instead (standards/decisions.md).

External links are not fetched. Standard library only.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
PAGE_MAX_BYTES = 4_000
CLAUDE = "@AGENTS.md\n"
GEMINI = "<!-- Do not edit. All agent instructions live in AGENTS.md. -->\n@./AGENTS.md\n"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from repo_standard import PEOPLE  # noqa: E402  one list for both checks

HUMANS = "humans"
AGENT_PAGES = ("AGENTS.md", "standards", "areas", "improvement", "templates")


def slug(heading: str) -> str:
    """GitHub's heading anchor: lowercase, drop punctuation, spaces to hyphens."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    text = FENCE.sub("", path.read_text(encoding="utf-8"))
    return {slug(m) for m in re.findall(r"^#+\s+(.+)$", text, re.M)}


def markdown_files() -> list[Path]:
    return sorted(
        p for p in ROOT.rglob("*.md") if ".git" not in p.relative_to(ROOT).parts
    )


def check_links(errors: list[str]) -> None:
    for md in markdown_files():
        text = FENCE.sub("", md.read_text(encoding="utf-8"))
        for target in LINK.findall(text):
            if re.match(r"^[a-z]+:", target):
                continue  # external (https:, mailto:)
            path_part, _, anchor = target.partition("#")
            dest = (md.parent / path_part).resolve() if path_part else md
            where = f"{md.relative_to(ROOT)}: link {target}"
            if not dest.exists():
                errors.append(f"{where} -> missing file")
            elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
                errors.append(f"{where} -> no heading #{anchor}")


def check_reachable(errors: list[str]) -> None:
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    for folder in ("standards", "areas"):
        for page in sorted((ROOT / folder).glob("*.md")):
            rel = page.relative_to(ROOT).as_posix()
            if f"]({rel}" not in agents:
                errors.append(f"AGENTS.md: does not link {rel}")
    rows = "\n".join(line for line in agents.splitlines() if line.startswith("|"))
    for rel in ("improvement/directive.md", "improvement/model-upgrade.md"):
        if f"]({rel}" not in rows:
            errors.append(f"AGENTS.md: no row of the table links {rel}")


def check_agent_files(errors: list[str]) -> None:
    for name, expected in (("CLAUDE.md", CLAUDE), ("GEMINI.md", GEMINI)):
        path = ROOT / name
        if not path.exists() or path.read_text(encoding="utf-8") != expected:
            errors.append(f"{name}: must contain exactly {expected!r}")


def links_into_humans(md: Path, text: str) -> list[str]:
    """Relative links in md's text that resolve inside humans/."""
    found = []
    for target in LINK.findall(FENCE.sub("", text)):
        if re.match(r"^[a-z]+:", target):
            continue
        path_part = target.partition("#")[0]
        if not path_part:
            continue
        dest = (md.parent / path_part).resolve()
        if dest == ROOT / HUMANS or (ROOT / HUMANS) in dest.parents:
            found.append(target)
    return found


def agent_pages() -> list[Path]:
    pages = []
    for name in AGENT_PAGES:
        path = ROOT / name
        pages += [path] if path.is_file() else sorted(path.rglob("*.md"))
    return pages


def check_humans_apart(errors: list[str]) -> None:
    for md in agent_pages():
        for target in links_into_humans(md, md.read_text(encoding="utf-8")):
            errors.append(
                f"{md.relative_to(ROOT).as_posix()}: links {target}. Agent pages "
                "never point agents at humans/."
            )
    index = ROOT / HUMANS / "README.md"
    if not index.exists():
        errors.append("humans/README.md: missing")
        return
    listed = index.read_text(encoding="utf-8")
    for page in sorted((ROOT / HUMANS).glob("*.md")):
        if page.name != "README.md" and f"]({page.name}" not in listed:
            errors.append(f"humans/README.md: does not link {page.name}")


def check_page_sizes(errors: list[str]) -> None:
    for folder in ("standards", "areas", HUMANS):
        for page in sorted((ROOT / folder).glob("*.md")):
            size = len(page.read_bytes())
            if size > PAGE_MAX_BYTES:
                errors.append(
                    f"{page.relative_to(ROOT).as_posix()}: {size} bytes, over the "
                    f"{PAGE_MAX_BYTES} budget. Cut it or split it."
                )


def people_named(text: str) -> list[str]:
    """Team members a text names, as whole words, ignoring case, or as the
    start of a CamelCase handle such as a GitHub login (NameSurname)."""
    return [p for p in PEOPLE if re.search(rf"(?i:\b{re.escape(p)})(?![a-z0-9_])", text)]


def check_no_people(errors: list[str]) -> None:
    for md in markdown_files():
        for person in people_named(md.read_text(encoding="utf-8")):
            errors.append(
                f"{md.relative_to(ROOT).as_posix()}: names {person}. Name a role "
                "(the studio lead, the owner, the author) or say 'locally'."
            )


def main() -> int:
    errors: list[str] = []
    check_links(errors)
    check_reachable(errors)
    check_agent_files(errors)
    check_page_sizes(errors)
    check_no_people(errors)
    check_humans_apart(errors)
    for e in errors:
        print(f"FAIL {e}")
    count = len(markdown_files())
    print(f"{'FAILED' if errors else 'OK'}: {count} pages, {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
