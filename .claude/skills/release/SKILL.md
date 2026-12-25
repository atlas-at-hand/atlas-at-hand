---
name: release
description: Release procedure with validation gates, the manifest, publishing to R2, the switch and rollback. Use when building, validating, publishing or rolling back a release, or changing the release pipeline.
---

# Release

Source rules: `docs/spec.md` sections 5 (Release pipeline) and 6 (Licences). A release is an immutable set of tiles, feature data and metadata, named by its date (`2026-12-17`). Its manifest names every file with its checksum, the sources with their versions, the code commit and the lock file that stands for the environment. `web/published.json` names the live release and where its data lie, and the Deploy workflow builds the site from it.

## Steps

1. **Derive** every source from a clean `main` into a new release: `uv run atlas derive <source> --release <name>` for each source and city, and `uv run python -m atlas.terrain_tiles <name>`. The sea-level records and the landscape come after the reconstructions. Parallel derivations each write the catalogue, so rebuild it once at the end with `atlas.catalogue.build_catalogue`. Never derive into a published release. If a city's sources are not on this computer, `uv run python -m atlas.derivations.city.revise <name> <city> --write` puts corrections to the texts, years and shapes of its landmarks into the new release; without `--write` it lists what differs in every city.
2. **Check and write the manifest:** `uv run atlas release <name> --previous <live release>`. `check` in `pipeline/src/atlas/release.py` holds the gates. Done when it prints the file count. It refuses uncommitted code.
3. **Publish:** with the variables of `~/.config/atlascloudflare` set, run `uv run --group publish atlas publish <name>`. It uploads to the R2 bucket `atlas-at-hand` under `releases/<name>/`, checks each file against the manifest, sends the manifest last, and refuses a release that is already there. Files that a published release holds already are not sent again: the new release's `shared.json` says where they lie.
4. **Look** at it before the switch: `VITE_RELEASE=<name> VITE_DATA_URL=<data address>/releases pnpm dev` in `web/`. Check the globe, the flat map, the text view, both poles, a date between snapshots, cities and a war.
5. **Switch:** a pull request that changes `release` in `web/published.json`. Once CI passes on `main`, the Deploy workflow sends the site to Cloudflare Pages. Release files are cached for a year, so they need no purge. Then open atlasathand.com in a fresh browser: on 2026-12-23 Cloudflare stored a wrong answer for the new script just after the switch, and the page stayed blank. `web/public/404.html` and the header of `/app/*` in `web/published.ts` prevent that, and the last step of the workflow checks it.

## Gates not yet checked by code

`check` covers publication, citations, product and vector dates, missing and stray files, and links. The data do not yet hold coverage tables, an evidence class per record, or flags for repaired geometry, and the build has no first-load size budget. Check those by eye where you can, and say in the pull request which were not checked.

## Rollback

Revert the pull request that changed `web/published.json`, or roll back to the previous deployment in the Pages dashboard. Keep every published release in the bucket: links with `r=` ask for one by name, and later releases read files from it.

## Room in the bucket

R2 is free up to 10 GB. Releases up to 2026-12-20.2 were published whole, so most of their files are copies. `atlas thin <release>` (with the publish group and the variables, as in step 3) takes the copies out of one:

1. Only once the site that reads `shared.json` is live, and never the live release, which the command refuses. Afterwards, a deployment from before `shared.json` cannot show a thinned release, so roll back with a revert instead of the Pages dashboard.
2. The first run writes the release's `shared.json` and deletes nothing.
3. A day or more later, run it with `--delete`. Deleting cannot be undone, so ask Mats first, with the number of files and gigabytes the command prints.
4. Open a link with `r=<release>` and look at the globe, a city and a war.
