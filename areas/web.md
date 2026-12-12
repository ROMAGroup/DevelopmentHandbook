# Web

Rules for anything that runs in a browser: the Website, Dashboard's web
app, and HTML reports other tools generate. Screens also follow
[ui.md](ui.md); servers follow [tools.md](tools.md).

## Stack
- Server code in Rust ([rust.md](../standards/rust.md)). UI in TypeScript
  with React where a real app is needed (Dashboard's choice and reason are
  in its `AGENTS.md`); plain HTML and CSS where it is not.
- Node version pinned in `package.json` `engines`; `npm ci`, never
  `npm install`, in CI. Commit the lock file.
- TypeScript strict, zero type errors, a test runner (Dashboard uses
  vitest) and a production build in CI.
- Prefer the platform over a library: a new npm package is named in the PR
  with why, like a new crate ([other-languages.md](../standards/other-languages.md)).

## Security
- Strict content security policy: `script-src 'self'`, no inline scripts or
  styles. Never loosen it to fit a library; pick another library.
- Login for anything not public; cookies `HttpOnly`, `Secure`,
  `SameSite=Strict`; state-changing requests protected against CSRF.
- Treat everything users type as untrusted: escape on output, limit link
  schemes, cap sizes.
- No analytics, trackers or third-party fonts, scripts or CDNs unless the
  studio lead agrees: they leak who visits.
- An installed web app (service worker) caches only the app's own files,
  never studio data.

## Quality
- Works on current Chrome, Firefox and Safari, desktop and phone.
- Fast on a slow phone: measure page weight and load time before and after
  any change that could grow them, and paste the numbers.
- Accessibility and screenshots per [ui.md](ui.md).
- Generated HTML reports are self-contained: no network requests.

## Website
- Purpose not decided yet and not a current priority (About's
  [repos.md](https://github.com/ROMAGroup/About/blob/main/repos.md)). Don't
  start it until the studio lead decides what it is for.
- It will be public: nothing private, nothing unannounced about the game.

## Open decisions
- What the Website is for, its stack and hosting. No default; ask.
