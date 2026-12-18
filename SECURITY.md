# Security

Atlas at hand is a static site on Cloudflare Pages, with its data in Cloudflare R2. It has no server, accounts or cookies of its own. It keeps a few settings in the browser's local storage. [PRIVACY.md](PRIVACY.md) says what Cloudflare sees.

## What to report

- A way to make the site run code or show content it shouldn't, for example through a link, a search or a text in `content/`.
- A way to make the pipeline run code or write outside its folders from a fetched source file.
- A compromised dependency or workflow in this repository.

Wrong coasts, dates or facts are not security problems. Open a [correction](https://github.com/atlas-at-hand/atlas-at-hand/issues/new?template=correction.yml) instead.

## How to report

[Report it privately](https://github.com/atlas-at-hand/atlas-at-hand/security/advisories/new), not as an issue. Say what you did, what happened and on which page. The project is maintained in spare time, so expect an answer within a week. Only the live site is supported.
