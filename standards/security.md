# Security

Every ROMA repo is public. Assume anything committed, pasted in an issue or
written in a PR is read by everyone, forever. Deleting a commit does not undo
it.

## Secrets and data
- Never commit secrets: API keys, tokens, passwords, private keys, `.env`
  files, server addresses or credentials of any kind.
- Read secrets from environment variables or a config file that is in
  `.gitignore`. Commit an example file with fake values (`.env.example`).
- CI secrets go in GitHub Actions secrets, never in workflow files.
- Never commit real studio data or personal details of anyone. Use fake
  sample data.
- Private game details (story, unannounced features, art) stay out of public
  repos until Pranav says otherwise. See About's
  [game.md](https://github.com/ROMAGroup/About/blob/main/game.md).
- If a secret is committed, tell Pranav at once and revoke it. Removing it from
  Git is not enough.

## Code
- Treat all input from files, the network and players as untrusted. Validate
  sizes and formats before using them; never panic on bad input.
- Use maintained libraries for cryptography and authentication. Never write
  your own.
- Any server or app that others can reach (Dashboard, Website) requires login
  for anything not meant to be public.

## Dependencies and licences
- Check a new dependency's licence is compatible with the repo's licence.
  Repos use different licences; read the repo's `LICENSE`.
- SourceControl is source-available, not open source. Never copy its code into
  another repo or paste it into an outside service without Pranav's
  permission.
- Keep dependencies up to date. Fix known vulnerabilities before new features.

## AI agents
- Run agents with permission prompts off only inside a VM, container or
  throwaway account. See [areas/agents.md](../areas/agents.md).
- Never give an agent production credentials.

## Reporting a vulnerability
Do not open a public issue. Tell Pranav directly.

## Decided by Pranav
- TODO(Pranav): a private contact for vulnerability reports (for a
  `SECURITY.md` in each repo). Default: GitHub private vulnerability reporting.
- TODO(Pranav): turn on GitHub secret scanning and Dependabot alerts for every
  repo. Default: yes.
- TODO(Pranav): licence for new repos. Current repos use BSD-2, BSD-3,
  Apache-2.0 and a proprietary licence.
