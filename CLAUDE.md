# Atlas at hand

A public atlas of 20,000 years of history of the Earth and its inhabitants. The code today covers physical geography. The full product and engineering spec is `docs/spec.md`, and the order of work is `docs/plan-webgl-and-world-at-war.md`.

The atlas is a static site with no running server. PostGIS is used only while building. Code is GPL-3.0 or later and the project's own content is CC BY-SA 4.0 (`NOTICE.md`).

The project skills in `.claude/skills/` hold the rules from the spec that are easy to get wrong. Once code implements a rule, the code becomes the source of truth, and the skill should point to it instead of restating it.

## Layout and commands

- `pipeline/` is the Python data pipeline (uv). Run `uv run pytest` there. The schema tests need `docker compose up -d db` at the repo root and `ATLAS_TEST_DATABASE_URL=postgresql://atlas:atlas@localhost:54330/atlas`. Without that variable they skip locally and fail in CI.
- `db/migrations/` holds the PostGIS schema as numbered SQL files. `uv run atlas migrate` applies them to `ATLAS_DATABASE_URL`.
- `sources/` holds one reviewed source record per upstream source version, plus a `.lock.json` per fetched source.
- `uv run atlas fetch <source-id>` downloads a source into `data/raw/`. `uv run atlas derive <source-id>` writes its products to `data/web/<release>/`: the catalogue, a small grid per date for the map, and Cloud Optimized GeoTIFFs for the inspector. The release is `dev` unless `--release` says otherwise. `--step <name>` runs one step; a wrong name lists the steps. Per-source steps live in `pipeline/src/atlas/derivations/`. They run in parallel with one worker per CPU, as far as memory allows; `ATLAS_WORKERS` overrides. With 4 workers ICE-6G_C takes 3 minutes and GLAC-1D (261 slices) 7.
- `world-at-war/` is the whole World at War project with its history: its hand-written `content/`, its build and its own site. Follow its own `CLAUDE.md` there. World at War stays a site of its own, built from github.com/matsakelarsson/world-at-war, so change its content, tools and site there. Then take the new commits in with `git subtree pull --prefix=world-at-war https://github.com/matsakelarsson/world-at-war.git main`.
- `ATLAS_RELEASE_DIR=../data/web/dev pnpm test worldAtWar` in `web/` compares the map of every year from 3000 BCE, and of every step of every war, with World at War's own code. Run it after changing `web/src/regions/`, `web/src/wars/` or `derivations/world_at_war.py`.
- States, borders, peoples, migrations, names, capitals, rivers, lakes and marshes come from World at War: `uv run atlas derive world-at-war` (16 seconds), after `npm ci --ignore-scripts` in `world-at-war/` once. It runs World at War's checks and build, then writes the atlas's files. `web/src/regions/` makes their triangles and lines in a worker and works out who holds what in a year, and `web/src/gl/regionLayer.ts` draws them. `web/src/regions/peoples.ts` finds a year's peoples, and `web/src/gl/markLayer.ts` draws their soft marks.
- Wars come from the same derivation. `web/src/wars/` holds their types, legend and looks (inks, markers, area patterns). `web/src/gl/groundLayer.ts` draws a step's areas and fronts, `web/src/views/StepOverlay.tsx` its arrows and markers, and `web/src/views/WarPanel.tsx` its text. Dates in these files are astronomical years with month and day behind the point (`key_date` in the importer, `web/src/regions/timeline.ts`).
- A war, a country or a commander being followed is a `Story` in the state and in the link (`war=`, `country=` or `commander=`, and `step=`). `web/src/wars/stories.ts` puts the steps of a country or a commander in order, with a commander's trips between them, from `steps.json` and `commanders/`. `web/src/data/wars.ts` loads what a story needs, and `web/src/search/search.ts` finds names, with the places of `names.json` from `web/src/search/places.ts`, which also holds well-known other names such as Istanbul. `keepInAddress` in `web/src/state/store.ts` decides what is a new entry for the back button.
- Names come from the same derivation (`names.json`). `web/src/names/nameLayer.ts` places and draws them on a canvas over the map once it has come to rest, and `web/src/regions/rooms.ts` finds the room for each in the worker. They give way to a war's markers and hide while the date slider runs.
- Sea ice that lasts through the summer: `uv run atlas derive sea-ice-index-4`, after fetching it and `glomap-2021`. It has two snapshots, the Last Glacial Maximum and 1981 to 2010. `derivations/sea_ice.py` says how they are made.
- The landscape, the map's default ground: `uv run atlas derive late-quaternary-environment-4` (3 minutes), after fetching it and `blue-marble-ng-2004`, and after `atlas.gebco_stream`. It is today's satellite picture as tiles that every date shares, plus a small grid per date with the estimated change in colour. `derivations/landscape.py` says how. `derivations/green_sahara.py` gives northern Africa its steppe, savanna and giant Lake Chad, from three small sources to fetch first: `african-6k-land-surface-1998`, `sahara-sahel-hydrology-2011` and `biome-6000-1`. `LANDSCAPE_FRAGMENT` in `web/src/gl/shaders.ts` draws it on the chosen reconstruction's terrain, sea and ice. The height colours and coastlines are off by default (`MEASURING` in `web/src/state/mapState.ts`).
- `web/src/gl/` is the WebGL2 renderer. It adds each date's grid to modern terrain that every date shares. Build that terrain once per release, before the map can draw:
  1. `uv run python -m atlas.gebco_stream` averages the 7.5 GB GEBCO grids while downloading, without storing them. It keeps 3.7 GB in `data/derived/`.
  2. `uv run python -m atlas.terrain_tiles [release]` cuts it into tiles (10 minutes, 0.6 GB). It needs ICE-6G_C fetched.
- After changing a shader, `terrain_tiles.py` or `grids.py`, compare the map with the pipeline: run `node scripts/read-gl-masks.mjs` in `web/` against a running preview, then `uv run python -m atlas.gl_check`. `node scripts/measure-map.mjs` measures frame times, with states, borders and a war if given a year from -2999 on. `shared/gl-case/` is the small case for CI, with the made-up states of `pipeline/tests/made_up_world.py`; `ATLAS_WRITE_GL_CASE=1 uv run pytest tests/test_terrain_tiles.py` writes it again after a format change.
- If a fetch fails with `CERTIFICATE_VERIFY_FAILED`, set `SSL_CERT_FILE` to the path `uv run python -c 'import certifi; print(certifi.where())'` prints.
- `data/` holds model data whose licences do not yet allow publishing. It is gitignored, and the Vite dev and preview servers serve `data/web` at `/data/` without copying it into `dist/`. Keep it out of anything published.
- `web/` is the React app (pnpm). Run `pnpm dev`, `pnpm test` for unit tests, and `pnpm e2e` for Playwright. The e2e tests serve a fixture catalogue, and they reuse a preview server already on port 4173, so stop any running preview first.
- `shared/chronology-cases.json` holds test cases that both the Python and TypeScript chronology code must pass.

## Installed skills to use

- `anthropic-skills:deep-research` when reviewing a data source's coverage, methods and licence before import.
- `run` to start the frontend and check a change in the real app.
- `claude-in-chrome` for visual checks that Playwright misses, such as polar tiles, ice symbols and the compare view.
- `dataviz` for coverage maps, uncertainty legends and evidence-class legends.
- `artifact-diagramming` for pipeline and release diagrams meant for contributors.
- `code-review` and `security-review` before merging. Security review matters most for code that reads fetched source files, share links or exports.
