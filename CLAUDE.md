# Atlas at hand

A public atlas of Earth's physical geography from 20,000 BCE to today. The full product and engineering spec is `docs/spec.md`.

The project skills in `.claude/skills/` hold the rules from the spec that are easy to get wrong. Once code implements a rule, the code becomes the source of truth, and the skill should point to it instead of restating it.

## Layout and commands

- `pipeline/` is the Python data pipeline (uv). Run `uv run pytest` there. The schema tests need `docker compose up -d db` at the repo root and `ATLAS_TEST_DATABASE_URL=postgresql://atlas:atlas@localhost:54330/atlas`. Without that variable they skip locally and fail in CI.
- `db/migrations/` holds the PostGIS schema as numbered SQL files. `uv run atlas migrate` applies them to `ATLAS_DATABASE_URL`.
- `sources/` holds one reviewed source record per upstream source version, plus a `.lock.json` per fetched source.
- `uv run atlas fetch <source-id>` downloads a source into `data/raw/`. `uv run atlas derive <source-id>` builds its products into `data/derived/` (Cloud Optimized GeoTIFF) and `data/web/<release>/` (catalogue, display images and tiles). `--step <name>` runs one step; `atlas derive <id> --step x` lists the steps when the name is wrong. Terrain and bedrock steps need GEBCO fetched. Per-reconstruction steps live in `pipeline/src/atlas/derivations/`. Steps run in parallel with one worker per CPU, capped at one per 3 GB of available memory. Set `ATLAS_WORKERS` to override. A full ICE-6G_C run takes about 10 minutes and GLAC-1D (261 slices) longer, and together they write over 400,000 tile files and tens of GB of rasters under `data/`.
- `data/` holds model data whose licences do not yet allow publishing. It is gitignored, and the Vite dev and preview servers serve `data/web` at `/data/` without copying it into `dist/`. Keep it out of anything published.
- `web/` is the React and Cesium app (pnpm). Run `pnpm dev`, `pnpm test` for unit tests, and `pnpm e2e` for Playwright. The e2e tests serve a fixture catalogue, and they reuse a preview server already on port 4173, so stop any running preview first.
- `shared/chronology-cases.json` holds test cases that both the Python and TypeScript chronology code must pass.

## Installed skills to use

- `anthropic-skills:deep-research` when reviewing a data source's coverage, methods and licence before import.
- `run` to start the frontend and check a change in the real app.
- `claude-in-chrome` for visual checks that Playwright misses, such as polar tiles, ice symbols and the compare view.
- `dataviz` for coverage maps, uncertainty legends and evidence-class legends.
- `artifact-diagramming` for pipeline and release diagrams meant for contributors.
- `code-review` and `security-review` before merging. Security review matters most for the feature API and export endpoints.
