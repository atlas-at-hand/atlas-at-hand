# Security

World at War is a static site on GitHub Pages: no server, accounts or
cookies of its own. It stores a few settings in the browser's local storage.
The battle sites (`waw-battle-*`) are built the same way and load shared files
from this site.

## What to report

- A way to make the site run code or show content it shouldn't: for example
  text in `content/` or a translation that is not escaped, or a source link
  that is not `http(s)`.
- A battle site that can be made to load files from somewhere other than this
  site and its own repository.
- A compromised dependency or workflow in this repository.

Wrong history, borders or names are not security problems: open a
[correction](https://github.com/atlas-at-hand/atlas-at-hand/issues/new?template=war-correction.yml)
instead.

## How to report

[Report it privately](https://github.com/atlas-at-hand/atlas-at-hand/security/advisories/new),
not as an issue. Say what you did, what happened and on which page.

This is a project maintained in spare time: expect an answer within a week.
A fix is deployed as soon as it is merged, so only the live site is supported.
