# Data models

How to code the records a repo stores: people, teams, roles, permissions,
projects and anything else with an id. What those things *mean* lives in
About's [org-model.md](https://github.com/ROMAGroup/About/blob/main/org-model.md);
this page says how to write them down.

## Names
- Use About's org-model names (Person, Agent, Team, Role, Permission,
  Repository, Project, Visibility). Don't invent synonyms. If you need a new
  entity, add it to org-model.md in About first.
- A Team of kind `role` and a permission Role are different things. Never
  use one where the other is meant.

## Types
- A closed set of values (visibility, kind, status, membership) is an enum in
  code and a `CHECK` constraint in storage, never a free string. Convert at
  the edge (request parsing, database read) and pass the enum inside.
- Wire and storage values are lowercase strings, the ones listed in
  org-model.md. Renaming an enum variant must not change them.
- Ids are opaque. Don't parse them, do arithmetic on them, or show internal
  ids where a name or slug would do.
- An id from another system (a GitHub login, a repository name) is stored
  as text in its own field, never reused as your own primary key.

## Access
- Code checks a Permission (`can("entries.edit")`), never a Role name, a Team
  kind or "is admin".
- Nobody can grant a Permission their Role doesn't have. One held through a
  Position can be used, not passed on.
- Agents get their own Permissions; they don't inherit the starting
  Person's by default.
- Who can see a record is decided in one place per repo, and every query
  goes through it.

## Changing a model
- Storage changes go in a new migration. Never edit a shipped one, and keep
  existing data readable.
- If another repo reads the data, it's an interface: version it in
  `INTERFACES.md` (see [documentation.md](documentation.md) and About's
  [working-across-repos.md](https://github.com/ROMAGroup/About/blob/main/working-across-repos.md)).
- Add a test for every access rule a model change adds or changes.
