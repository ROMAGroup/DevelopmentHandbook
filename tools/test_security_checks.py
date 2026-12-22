"""Tests for security_checks.py. Run: python3 -m unittest discover -s tools

Each rule has the forms it must catch and the near misses it must let pass.
Fake keys are put together here, so this file holds none itself.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import security_checks as sc  # noqa: E402

HEAD = "on: push\npermissions:\n  contents: read\njobs:\n  a:\n    runs-on: ubuntu-latest\n"


def step(text: str) -> str:
    return HEAD + "    steps:\n" + text


class Workflows(unittest.TestCase):
    def found(self, text, name="ci.yml"):
        return sc.workflow_errors(name, text)

    def assertCaught(self, text, word, name="ci.yml"):
        errors = self.found(text, name)
        self.assertEqual(len(errors), 1, f"{errors}\n{text}")
        self.assertIn(word, errors[0])

    def test_outside_text_in_a_script_is_caught(self):
        for expr in (
            "github.event.pull_request.title", "github.head_ref", "inputs.name",
            "GitHub.Event.issue.body", "github['event'].issue.title", "github . event.x",
            "toJSON(github)", "format('{0}', github.event.x)", "env.TITLE", "github.*.title",
            "github.sha || github.head_ref", "\n  github.head_ref\n",
        ):
            with self.subTest(expr=expr):
                self.assertCaught(step("      - run: |\n          echo \"${{ %s }}\"\n" % expr.replace("\n", "\n            ")), "runs as code")

    def test_every_way_to_write_a_script_is_read(self):
        bad = "${{ github.head_ref }}"
        for text in (
            f"      - run: echo {bad}\n",
            f"      - name: x\n        run: >-\n          echo\n\n          {bad}\n",
            f"      - name: x\n        \"run\" : echo {bad}\n",
            f"      - run: echo a\n          {bad}\n",
            f"      - {{name: x, run: 'echo {bad}'}}\n",
            f"      - {{name: x, run: 'echo\n          {bad}'}}\n",
            f"      - run:\n          echo {bad}\n",
            f"      - run: |\n          # {bad}\n          true\n",
            f"      - uses: actions/github-script@v9\n        with:\n          script: |\n            f('{bad}')\n",
        ):
            with self.subTest(text=text):
                self.assertCaught(step(text), "runs as code")
        self.assertCaught(step("      - run: *shared\n"), "alias")

    def test_safe_uses_pass(self):
        for text in (
            "      - run: echo \"$TITLE\"\n        env:\n          TITLE: ${{ github.event.issue.title }}\n",
            "      - if: github.event.action == 'x'\n        run: echo ${{ github.sha }} ${{ github.event_name }}\n",
            "      - run: echo ${{ matrix.os }} ${{ steps.env.outputs.inputs }} ${{ github.token }}\n",
            "      - run: echo ${{ 'github.event.x' }}\n",
            "      # - {run: 'echo ${{ github.head_ref }}'}\n      - run: echo inputs github.event env\n",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.found(step(text)), [])

    def test_a_map_called_run_is_no_script(self):
        self.assertEqual(self.found(HEAD + "    defaults:\n      run:\n        working-directory: ${{ inputs.dir }}\n"), [])
        self.assertEqual(self.found(HEAD + "    defaults:\n      run: # where\n\n        # here\n        working-directory: ${{ inputs.dir }}\n"), [])
        self.assertCaught(step("      - run: |\n          Title: ${{ github.head_ref }}\n"), "runs as code")
        self.assertCaught(step("      - run: # hi\n          'note: ${{ github.head_ref }}'\n"), "runs as code")
        self.assertCaught(step("      - run:\n          x:${{ github.head_ref }}\n"), "runs as code")
        self.assertCaught(step('      - run:\n          "\\": ${{ github.head_ref }}"\n'), "runs as code")
        self.assertEqual(self.found(HEAD + "    defaults:\n      run:\n        'working-directory': ${{ inputs.dir }}\n"), [])
        self.assertEqual(self.found(HEAD.replace("jobs:", "defaults:\n  run:\n    \"working-directory\": ${{ inputs.dir }}\njobs:")), [])
        job = step("      - env:\n          T: ${{ github.head_ref }}\n        run: echo \"$T\"\n").replace("  a:\n", "  run:\n")
        self.assertEqual(self.found(job), [])
        self.assertCaught(job.replace('"$T"', "${{ github.head_ref }}"), "runs as code")

    def test_permissions(self):
        self.assertCaught(HEAD.replace("permissions:\n  contents: read\n", "") + "    permissions:\n      contents: read\n", "no top-level")
        self.assertEqual(self.found(step("      - run: tool --write-all\n")), [])
        self.assertCaught(HEAD.replace("permissions:\n  contents: read\n", ""), "no top-level")
        self.assertCaught(HEAD.replace("permissions:\n  contents: read\n", "# permissions: read\n"), "no top-level")
        self.assertCaught(HEAD.replace(":\n  contents: read", ": write-all"), "every permission")
        self.assertEqual(self.found(HEAD.replace(":\n  contents: read", ": {}")), [])

    def test_pull_request_target(self):
        for on in ("on:\n  pull_request_target:", "on: pull_request_target", "on: [push, pull_request_target]",
                   "on:\n  - pull_request_target", 'on: {"pull_request_target": {}}'):
            with self.subTest(on=on):
                self.assertCaught(HEAD.replace("on: push", on), "stranger")
                self.assertEqual(self.found(HEAD.replace("on: push", on), "review-gate.yml"), [])
        with_steps = step("      - run: true\n").replace("on: push", "on: pull_request_target")
        self.assertCaught(with_steps, "stranger", "review-gate.yml")
        self.assertEqual(self.found("# not pull_request_target\n" + HEAD), [])

    def test_production_environment(self):
        for env in ("environment: production", "environment: 'Production'", "environment: ${{ vars.E }}",
                    "environment:\n      url: https://x\n      name: production", "environment: {name: production}",
                    "environment: *e", "environment:\n      production", "environment:\n      name: ${{ vars.E }}"):
            with self.subTest(env=env):
                self.assertCaught(HEAD + f"    {env}\n", "production")
                self.assertEqual(self.found(HEAD + f"    {env}\n", "deploy.yml"), [])
        for name in ("redeploy.yml", "deploy.yml.yaml"):
            self.assertCaught(HEAD + "    environment: production\n", "production", name)
        for env in ("environment: review-gate", "environment: staging # never production", "environment:\n      name: github-pages\n      url: ${{ steps.d.outputs.page_url }}",
                    "environment:\n      name: docs\n    services:\n      name: production", "env:\n      X: production"):
            with self.subTest(env=env):
                self.assertEqual(self.found(HEAD + f"    {env}\n"), [])

    def test_outside_actions_beside_a_secret_are_pinned(self):
        uses = "      - uses: someone/tool@v2\n"
        for secret in ("${{ secrets.TOKEN }}", "${{ secrets['TOKEN'] }}", "${{ toJSON(secrets) }}"):
            with self.subTest(secret=secret):
                self.assertCaught(step(uses + f"        env:\n          T: {secret}\n"), "Pin it")
        self.assertCaught(step(uses) + "    secrets: inherit\n", "Pin it")
        self.assertCaught(step("      - uses: someone/tool@" + "a1" * 20 + "x\n        env:\n          T: ${{ secrets.T }}\n"), "Pin it")
        for word in ("      - name: Audit (deps, secrets)\n        run: true\n", "      - run: python3 tools/secrets.py\n"):
            self.assertEqual(self.found(step(uses + word)), [])
        self.assertEqual(self.found(step(uses + "      - run: echo ${{ needs.secrets.result }} ${{ needs.no-secrets.result }}\n")), [])
        self.assertCaught(step("      - {uses: docker://alpine:3}\n      - env: {T: '${{ secrets.T }}'}\n"), "docker://alpine:3")
        self.assertCaught(step("      - {uses: docker://alpine:3}\n      - env: {T: '${{ SECRETS.T }}'}\n"), "docker://alpine:3")
        for ok in ("someone/tool@" + "a1" * 20, "docker://x@sha256:" + "a1" * 32, "actions/checkout@v7", "github/codeql-action@v4",
                   "ROMAGroup/Dashboard/report-action@main", "./local"):
            with self.subTest(ok=ok):
                self.assertEqual(self.found(step(f"      - uses: {ok}\n        env:\n          T: ${{{{ secrets.T }}}}\n")), [])
        self.assertCaught(step("      - uses: someone/tool@a1a1a1a\n        env:\n          T: ${{ secrets.T }}\n"), "Pin it")
        self.assertEqual(self.found(step(uses)), [])
        self.assertEqual(self.found(step(uses + "        env:\n          T: ${{ secrets.GITHUB_TOKEN }}\n")), [])


class Repo(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        self.addCleanup(self.dir.cleanup)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_keys_and_key_files(self):
        body = "MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQ"
        pem = "-----BEGIN {}PRIVATE KEY-----"
        for name, text in {
            ".env": "", "server/.env.production": "", "a.p12": "", "a.PFX": "", "a.jks": "", "a.keystore": "", "a.ppk": "",
            "g.asc": pem.format("PGP ").replace("KEY", "KEY BLOCK") + "\n\n" + body,
            "e.py": f"'{pem.format('')}\\n'\n  '{body}'", "h.js": f"['{pem.format('')}',\n '{body}']", "f.js": f'"{pem.format("")}\\n" +\n "{body}"',
            "a.txt": pem.format("RSA ") + "\n" + body,
            "b.rs": 'let k = "' + pem.format("") + "\\n" + body + '";',
            "c.txt": pem.format("RSA ") + "\r\nProc-Type: 4,ENCRYPTED\r\n\r\n" + body,
            **{f"{kind}.md": f"sc-{kind}" + "-key-v1:" + "0f" * 32 for kind in ("vault", "recovery", "approver", "runner")},
        }.items():
            with self.subTest(name=name):
                self.write(name, text)
                errors = sc.secret_errors(self.root)
                self.assertEqual(len(errors), 1, errors)
                self.assertTrue(errors[0].startswith(f"{name}: looks like"))
                self.assertNotIn("0f0f", errors[0])
                (self.root / name).unlink()

    def test_near_misses_pass(self):
        for name in (".env.example", ".env.dist", "ca.pem"):
            self.write(name, "KEY=\n")
        self.write("pub.txt", "-----BEGIN RSA PRIVATE KEY-----\nx\n-----END RSA PRIVATE KEY-----\n" + "ab" * 40)
        self.write("docs/env.md", "Copy `.env.example` to `.env`. Files start `-----BEGIN PRIVATE KEY-----`, since " + "0f" * 20 + ".\n" + "word " * 60)
        self.write("t.rs", '"-----BEGIN RSA PRIVATE KEY-----\\nMIIabc\\n-----END RSA PRIVATE KEY-----"')
        self.write("rules.md", "never hold `sc-approver-key-v1:`")
        self.write("src/keyboard.key.rs", "")
        self.assertEqual(sc.secret_errors(self.root), [])

    def test_a_link_is_not_followed(self):
        self.write("x/.env", "")
        (self.root / "settings.env").symlink_to(self.root / "x" / ".env")
        (self.root / "b.p12").symlink_to(self.root / "x" / ".env")
        self.assertEqual([e.split(":")[0] for e in sc.secret_errors(self.root)], ["x/.env"])

    def test_a_file_git_ignores_is_no_finding(self):
        self.write(".env", "KEY=1\n")
        self.write(".gitignore", ".env\n")
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.assertEqual(sc.security_errors(self.root), [])
        subprocess.run(["git", "-C", str(self.root), "add", "-f", ".env"], check=True)
        self.assertEqual(len(sc.security_errors(self.root)), 1)

    def test_odd_files_do_not_crash_it(self):
        self.write("x/action.yml/readme", "")
        self.write(".github/workflows/ci.yml", HEAD)
        (self.root / ".github/workflows/ci.yml").write_bytes(HEAD.encode() + b"# \xe9\n")
        (self.root / ".github/workflows/gone.yml").symlink_to("nowhere")
        subprocess.run(["git", "init", "-q", str(self.root / "sub")], check=True)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        who = ["-c", "user.name=a", "-c", "user.email=a@studio.example"]
        subprocess.run(["git", "-C", str(self.root / "sub"), *who, "commit", "-q", "--allow-empty", "-m", "x"], check=True)
        subprocess.run(["git", "-C", str(self.root), "add", "-A"], check=True, capture_output=True)
        self.assertEqual(sc.security_errors(self.root), [])

    def test_workflows_and_actions_are_both_read(self):
        run = "runs:\n  using: composite\n  steps:\n    - run: echo ${{ inputs.x }}\n      shell: bash\n"
        self.write("tool/action.yml", run)
        self.write("tool2/action.yaml", run)
        self.write("node_modules/x/action.yml", run)
        self.write(".github/workflows/ci.yaml", "on: push\n")
        errors = sc.security_errors(self.root)
        self.assertEqual([e.split(":")[0] for e in errors], [".github/workflows/ci.yaml", "tool/action.yml", "tool2/action.yaml"])

    def test_repo_standard_runs_these(self):
        self.write(".github/workflows/ci.yml", "on: push\n")
        done = subprocess.run([sys.executable, str(Path(sc.__file__).with_name("repo_standard.py")), str(self.root)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 1)
        self.assertIn("no top-level `permissions:`", done.stdout)


if __name__ == "__main__":
    unittest.main()
