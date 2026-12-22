"""Security checks every ROMA repo's CI runs, as part of repo_standard.py.

Workflows and composite actions (standards/ci.md, standards/deploys.md):
- text an outsider can write (a PR title, a branch name, an input) never goes
  into a script through `${{ }}`, where it would run as code,
- every workflow says which `permissions` it needs, and none asks for all,
- `pull_request_target`, which gives a stranger's PR this repo's rights, is
  used only by review-gate.yml, and only to call the shared gate,
- the `production` environment is named only by a deploy workflow,
- a workflow that reads a secret pins every action from outside ROMA and
  GitHub to a full commit id, since a tag can be moved to other code.

Files:
- no committed key file, `.env`, private key or SourceControl key. GitHub's
  own scanner knows the tokens of big services; it doesn't know these.

The workflow reader goes line by line (standard library only), so where a
form can't be read it fails and says how to write it instead of passing.
It stops mistakes, not someone hiding what they do: review does that.
Findings never quote what they found.
"""

import re
import subprocess
from pathlib import Path

EXPR = re.compile(r"\$\{\{(.*?)\}\}", re.S)
# Expressions ignore case. `github[...]`, `github.*` and `github` as a whole
# can reach any field, so they count too. event_name and event_path are safe.
UNTRUSTED = re.compile(
    r"\bgithub\s*\.\s*(?:event\b|head_ref\b|\*)|\bgithub\b(?!\s*[.\w-])"
    r"|(?<![.\w-])(?:inputs|env)\b",
    re.I,
)
KEY = r"""["']?(?:run|script)["']?\s*:(?=\s|$)"""
SCRIPT = re.compile(rf"^(\s*(?:-\s+)*){KEY}\s*(.*)$")
FLOW_SCRIPT = re.compile(rf"[{{,]\s*{KEY}(.*)$")
ENVIRONMENT = re.compile(r"""^\s*(?:-\s+)?["']?environment["']?\s*:\s*(.*)$|[{,]\s*["']?environment["']?\s*:\s*(.*)$""")
USES = re.compile(r"""^\s*(?:-\s+)?["']?uses["']?\s*:\s*["']?([^"'\s#]+)|[{,]\s*["']?uses["']?\s*:\s*["']?([^"'\s,}]+)""", re.M)
OWN = re.compile(r"^(?:\./|romagroup/|actions/|github/)", re.I)
PINNED = re.compile(r"@(?:[0-9a-f]{40}|sha256:[0-9a-f]{64})$")

KEY_FILE = re.compile(r"(?:^|/)(?:\.env(?:\.[^/]+)?|id_(?:rsa|dsa|ecdsa|ed25519)|[^/]+\.(?:pem|key|p12|pfx|jks|keystore|ppk))$", re.I)
EXAMPLE = re.compile(r"\.(?:example|sample|template)$", re.I)
SECRETS = (
    # The start of a real key's body, on a new line or after a written "\n".
    ("a private key", re.compile(rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----(?:\s|\\[nr])*[\"']?(?:(?s:(?!-----).){0,200}?(?:\s|\\n))?[A-Za-z0-9+/=]{48}")),
    ("a SourceControl key", re.compile(rb"\bsc-(?:vault|recovery|approver|runner)-key-v1:[0-9a-fA-F]{64}")),
)


def code_lines(text: str) -> list[str]:
    """The lines that aren't YAML comments."""
    return [ln for ln in text.splitlines() if not ln.lstrip().startswith("#")]


def scripts(text: str) -> list[str]:
    """What each `run:` or `script:` holds, comments in it included: GitHub
    fills in `${{ }}` there too."""
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if line.lstrip().startswith("#"):
            continue
        if m := SCRIPT.match(line):
            body = [m[2]]
            while i < len(lines) and (
                not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > len(m[1])
            ):
                body.append(lines[i])
                i += 1
            out.append("\n".join(body))
        elif m := FLOW_SCRIPT.search(line):
            out.append(m[1])
    return out


def injection_errors(where: str, text: str) -> list[str]:
    errors = []
    for script in scripts(text):
        if script.startswith("*"):
            errors.append(f"{where}: a script written as a YAML alias can't be checked; write it out")
        for expr in EXPR.findall(script):
            if UNTRUSTED.search(re.sub(r"'(?:[^']|'')*'", "''", expr)):
                errors.append(
                    f"{where}: a script holds ${{{{{expr}}}}}, which runs as code if someone "
                    f"writes code there. Set it under `env:` and use \"$NAME\" "
                    f"(DevelopmentHandbook standards/ci.md)"
                )
    return errors


def environments(lines: list[str]) -> list[str]:
    """The name each `environment:` gives, on its line or as `name:` under it."""
    out = []
    for i, line in enumerate(lines):
        if not (m := ENVIRONMENT.search(line)):
            continue
        value = (m[1] or m[2] or "").strip()
        if not value:
            indent = len(line) - len(line.lstrip(" -"))
            for below in lines[i + 1 :]:
                if below.strip() and len(below) - len(below.lstrip()) <= indent:
                    break
                if n := re.match(r"""\s*["']?name["']?\s*:\s*(.*)$""", below):
                    value = n[1]
        out.append(value)
    return out


def workflow_errors(name: str, text: str) -> list[str]:
    where = f".github/workflows/{name}"
    errors = injection_errors(where, text)
    code = "\n".join(code_lines(text))

    top = re.search(r"""^["']?permissions["']?\s*:(.*)$""", code, re.M)
    if not top:
        errors.append(f"{where}: no top-level `permissions:`; start from `contents: read`")
    if re.search(r"\bwrite-all\b", code):
        errors.append(f"{where}: asks for every permission; name the ones it needs")

    if re.search(r"""(?:^|[\s\[{,"'])pull_request_target(?:$|[\s\]},:"'])""", code, re.M):
        if name != "review-gate.yml" or re.search(r"""^\s*["']?steps["']?\s*:""", code, re.M):
            errors.append(
                f"{where}: `pull_request_target` runs a stranger's PR with this repo's rights. "
                f"Only review-gate.yml may use it, with no steps of its own"
            )

    if not re.match(r"deploy[\w-]*\.ya?ml$", name):
        for value in environments(code.splitlines()):
            if re.search(r"\bproduction\b|\$\{\{|^\s*\*", value, re.I):
                errors.append(
                    f"{where}: names the `production` environment, or one worked out at run time. "
                    f"Only a deploy workflow may (DevelopmentHandbook standards/deploys.md)"
                )

    secrets = re.findall(r"\bsecrets\b\s*(?:\.\s*([\w-]+)|\[|:\s*inherit|\))", code)
    if any(s.upper() != "GITHUB_TOKEN" for s in secrets):
        for a, b in USES.findall(code):
            action = a or b
            if not OWN.match(action) and not PINNED.search(action):
                errors.append(
                    f"{where}: reads a secret and uses {action}, which its owner can change. "
                    f"Pin it to a full commit id"
                )
    return errors


def tracked(root: Path) -> list[str] | None:
    """Files Git holds, so a local `.env` that Git ignores is no finding."""
    try:
        done = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True)
    except OSError:
        return None
    if done.returncode:
        return None
    return [n.decode("utf-8", "surrogateescape") for n in done.stdout.split(b"\0") if n]


def secret_errors(root: Path) -> list[str]:
    names = tracked(root)
    if names is None:
        names = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    errors = []
    for name in sorted(names):
        path = root / name
        if path.is_symlink() or not path.is_file():
            continue
        found = [what for what, pattern in SECRETS if pattern.search(path.read_bytes())]
        if KEY_FILE.search(name) and not EXAMPLE.search(name):
            found.append("a key or settings file")
        for what in found:
            errors.append(
                f"{name}: looks like {what}. If it is real, treat it as leaked (DevelopmentHandbook "
                f"standards/security.md); if it is a test's, build it when the test runs"
            )
    return errors


def security_errors(root: Path) -> list[str]:
    errors = []
    folder = root / ".github" / "workflows"
    for wf in sorted(folder.glob("*.y*ml")):
        errors += workflow_errors(wf.name, wf.read_text(encoding="utf-8"))
    for action in sorted(root.rglob("action.y*ml")):
        if not {".git", "node_modules", "target"} & set(action.relative_to(root).parts):
            errors += injection_errors(action.relative_to(root).as_posix(), action.read_text(encoding="utf-8"))
    return errors + secret_errors(root)
