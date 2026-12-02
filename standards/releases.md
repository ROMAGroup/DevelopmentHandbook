# Versions and releases

Nothing ships yet. This page covers versioning now, and gets release rules
when there is something to release.

## Versions
- Libraries, tools and interfaces use [Semantic Versioning](https://semver.org):
  `MAJOR.MINOR.PATCH`. A breaking change bumps MAJOR.
- Interfaces between repos are versioned in the producer's `INTERFACES.md`
  (see [About/working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md)
  and the [template](../templates/INTERFACES.md)).
- Tag releases on `main` as `v<version>`, for example `v0.3.1`.
- Anything before `1.0.0` may break between minor versions. Say so in the
  changelog.

## Changelog
- Repos that publish releases keep a `CHANGELOG.md`, newest first, with
  sections Added, Changed, Fixed, Removed.
- Each user-visible PR adds a line under "Unreleased".

## Decided by Pranav
- TODO(Pranav): how game builds are made, numbered and distributed (store,
  itch.io, playtest builds).
- TODO(Pranav): who can tag a release. Default: Pranav.
