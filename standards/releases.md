# Versions and releases

Nothing ships to players yet. This page covers versioning now, and gets
release rules when there is something to release.

## Versions
- Libraries, tools and interfaces use [Semantic Versioning](https://semver.org):
  `MAJOR.MINOR.PATCH`. A breaking change bumps MAJOR.
- Interfaces between repos are versioned in the producer's `INTERFACES.md`
  (see [About/working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md)
  and the [template](../templates/INTERFACES.md)). Keep the old version
  working until every reader has moved off it.
- Stored formats (files on disk, database schemas) carry a version and stay
  readable by newer code ([data-models.md](data-models.md)).
- Tag releases on `main` as `v<version>`, for example `v0.3.1`.
- Anything before `1.0.0` may break between minor versions. Say so in the
  changelog.

## Changelog
- Repos that publish releases keep a `CHANGELOG.md`, newest first, with
  sections Added, Changed, Fixed, Removed.
- Each user-visible PR adds a line under "Unreleased".

## Shipping
- A release is built by CI from a tagged commit, never from someone's
  machine, so anyone can rebuild it.
- Publishing or anything players or outsiders can see needs the studio
  lead's go-ahead ([decisions.md](decisions.md)). Services deploy only
  through their pipeline ([deploys.md](deploys.md)).

## Open decisions
- How game builds are made, numbered and distributed (store, itch.io,
  playtest builds). Default: none until the game exists.
- Who can tag a release. Default: the studio lead.
