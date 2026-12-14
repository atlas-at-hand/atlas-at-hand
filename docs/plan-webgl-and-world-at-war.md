# Plan: own WebGL renderer, and World at War inside the atlas

Written 2026-12-14. Status: decisions D1 to D5 made by the owner on 2026-12-14. Which host to use waits on the step 1 measurements. Step 1 comes first.

## Goal

The owner wants Atlas at hand to become 20,000 years of history of the Earth and its inhabitants, drawn with WebGL, and later to take in World at War (github.com/matsakelarsson/world-at-war). Both projects should live in one repository with all their data.

## Where the two projects stand

**Atlas at hand** (this repository) covers physical geography only (`docs/spec.md` section 1). The Python pipeline in `pipeline/` turns ICE-6G_C, GLAC-1D and GEBCO into Cloud Optimized GeoTIFFs and pre-drawn display tiles. A full ICE-6G_C and GLAC-1D run writes over 400,000 tile files and tens of GB under `data/`. The web app in `web/` is TypeScript, React and CesiumJS. Cesium already draws with WebGL. It drapes one pre-drawn image or tile set per date over the globe, so changing the date loads a whole new set of tiles. ICE-6G_C and GLAC-1D have no licence yet, so `data/` stays internal (`docs/permission-requests.md`).

**World at War** is a static site in plain JavaScript with no framework and no build step for the page. Its one runtime dependency is `topojson-client`. It covers wars, borders, peoples, migrations and commanders from 3000 BCE to today: 1,740 wars, each one a YAML file. The globe (`site/globe.js`) fills Natural Earth admin-1 regions, called atoms, with the colour of their owner on the chosen date, and draws borders only where neighbouring owners differ. It draws with canvas 2D, in a worker, and the overlays are SVG. A first visit must load under 1.2 MB gzip. The code and content are GPL-3.0 with attribution terms (its `NOTICE.md`). Its borders are drafted from historical-basemaps, which is GPL-3.0. It is hosted on GitHub Pages, with a build of about 120 MB.

## Why an own renderer

The data in both projects has the same shape: things that stay put, plus a date that changes how they look.

- In the atlas, the coastline for a date is modern GEBCO terrain plus the reconstruction's change in height, compared with that slice's sea level. The fine terrain stays the same for every date, and only the coarse change grid moves. One ICE-6G_C slice at 10 arc-minutes is a 2160 × 1080 grid, small enough to be one GPU texture. A shader can apply the rule per pixel at draw time, so a date change uploads one small texture instead of loading a new tile set. Most of the 400,000 pre-drawn tiles become unnecessary. Comparing GLAC-1D with ICE-6G_C becomes a second texture.
- In World at War, the atoms stay put and the date only picks their colours. In WebGL the colours become a small texture, so a year change uploads a few kilobytes and turning the globe costs almost nothing in JavaScript.

Cesium is built for imagery and terrain that do not change with a date, served as tiles. It does not let a custom shader colour the globe from data textures in this way.

What an own renderer gives up, and must then provide itself: loading terrain by viewport and zoom, both poles, picking, text labels, thick lines with round joins and dashes, the flat map and the compare view (`docs/spec.md` section 3), and recovery when the browser loses the GPU context. Spec section 5 already asks to "keep map state independent of the renderer", which makes the swap possible.

## Decisions to make

Each decision lists the options, a recommendation and what it changes. Record the answer under each one as it is made.

### D1. Scope: the Earth and its inhabitants

The spec covers physical geography and includes people only where they changed the land. World at War adds peoples, states, borders, wars, migrations and commanders.

- **Recommendation:** widen the scope as the goal says. Rewrite spec section 1 and add layers to section 2: peoples and migrations, states and borders, wars, commanders. Name their sources in section 4: historical-basemaps, Natural Earth, and the project's own hand-written content.
- **Check:** World at War starts at 3000 BCE. The atlas would show people from 20,000 BCE only as far as the evidence goes, using the existing coverage states (covered, unmapped, documented absence).

Answer (2026-12-14): widen the scope to all four of: states, wars and borders; peoples and migrations; settlements and archaeological sites; animals and plants (such as megafauna, species ranges and domestication). Each new layer needs its sources reviewed like the existing ones before import.

### D2. Renderer: own WebGL2 or keep Cesium

- **Own WebGL2:** small, built around dates, smooth on phones, shared by both projects. All the work listed above under "what an own renderer gives up" falls on the project.
- **Keep Cesium:** terrain, tiling, poles, picking, labels and 2D come free. Dates stay as pre-drawn tile sets. World at War's atom colours and borders would have to be Cesium primitives with colours updated per instance.
- **WebGPU** now ships in the major browsers, but older phones and some platforms still lack it. Use WebGL2 and keep the renderer small enough to port later.
- **Recommendation:** own WebGL2, but only if step 1 passes. Decide after step 1, from its measurements.

Answer (2026-12-14): own WebGL2 renderer, after the step 1 test. Cesium is replaced only if step 1 passes.

### D3. One web stack

The atlas uses TypeScript, React, Vite, Vitest and Playwright. World at War uses plain JavaScript modules, Node tests and its own probe and compare tools.

- **Recommendation:** keep the atlas stack: TypeScript and Vite. Write the renderer as plain TypeScript with no React inside, and use React only for panels and controls. Port World at War's modules to TypeScript as they move. Keep World at War's first-load budget as a build check in the new site.

Answer (2026-12-14): TypeScript and Vite, as recommended.

### D4. What "all the data in one repository" means

Tens of GB of rasters and tiles cannot live in git or on GitHub Pages, and the model data cannot be published yet.

- **Recommendation:** the repository holds everything written by hand, plus everything needed to rebuild the rest. That means source records, the pipeline, World at War's content (wars, borders, commanders, splits, translations) and its build. Built data goes to object storage behind a CDN, switched by the atomic release manifest (spec section 5). World at War's per-century data files become one more product in that release. Data whose licence does not allow publishing stays in the gitignored `data/` until permission is recorded in its source record.

Answer (2026-12-14): built data goes to storage behind a CDN, and the owner wants size and cost kept as low as possible. The atlas stays fully static, with no running server. The host is chosen after step 1 measures the size; see "Keeping size and cost down".

### D5. Licence

The atlas plans MIT for code and CC BY 4.0 for derived data. World at War is GPL-3.0 with section 7 attribution terms. The borders derived from historical-basemaps stay GPL-3.0 whatever the owner decides. World at War's code and content so far are all by the owner, apart from Dependabot updates, so the owner can relicense them.

- **Option A:** the whole repository becomes GPL-3.0 with World at War's attribution terms. Simplest, and it matches the borders.
- **Option B:** the atlas code stays MIT, and World at War's parts stay GPL-3.0 in their own folders, each with its own LICENSE. The combined website is then GPL-3.0 as a whole.
- **Option C:** the owner relicenses World at War's own code to MIT. The historical-basemaps borders stay GPL-3.0 as data in their own folder.
- **Recommendation:** decide before any World at War code moves in. Check the choice against each source's terms, which the source records already list.

Licensing has three layers, chosen separately:

1. **Code.** Answer (2026-12-14): GPL-3.0 for all code, with World at War's section 7 attribution terms. This replaces the MIT planned for the atlas; the permission emails in `docs/permission-requests.md` say MIT and must be changed before they are sent.
2. **Content the owner writes** (wars, corrected borders, commanders, labels, notes, derived products where the sources allow). Answer (2026-12-14): CC BY-SA 4.0. It keeps changed versions open, like the GPL chosen for the code, and Creative Commons declares CC BY-SA 4.0 one-way compatible with GPL-3.0, so this content can be combined into GPL-3.0 works.
3. **Other people's data** keeps its source's terms, and products derived from it follow them. GEBCO and Natural Earth are public domain (GEBCO asks for attribution and no implied endorsement). ICE-6G_C and GLAC-1D have no licence and wait on permission. GAPSLIP is CC BY 4.0 or CC BY-SA 4.0 (its documents disagree). Borders drafted from historical-basemaps stay GPL-3.0. The source records already hold these terms, and every product carries the terms of all its inputs.

## Keeping size and cost down

The tens of GB under `data/` today are mostly display tiles drawn for every date. With the own renderer, the site ships data instead of pictures, and the size is roughly (estimates, to be measured in step 1):

- GEBCO terrain, once for all dates: the largest part. Stopping its pyramid at about 30 arc-seconds (about 1 km) instead of 15 arc-seconds cuts it to about a quarter.
- ICE-6G_C (48 slices) and GLAC-1D (261 slices) as coarse change grids: likely tens of MB together.
- World at War's built data: about 120 MB today.

That suggests 1 to 3 GB in total. Hosting, cheapest first:

1. GitHub Pages, if the whole published site stays under its 1 GB limit (and about 100 GB of traffic a month). Free; World at War is already there.
2. Cloudflare R2 behind Cloudflare's CDN otherwise: no charge for downloads and a free storage allowance. Check current prices before choosing.

A server costs more than storage. Spec section 5 asks for PostgreSQL/PostGIS and a documented feature API, which means a server to pay for and keep running. Decided (2026-12-14): the atlas stays static. PostGIS is used only while building, and the feature API is published as static files made at each release. Queries are limited to what static files can answer.

## Steps

### Step 1. Prove the renderer on sea level and ice

Build a small WebGL2 globe as its own page in `web/`, for example `web/gl/`, outside the React app. Give it a date slider. Use one GEBCO grid downsampled to 5 arc-minutes (4320 × 2160) as the fixed terrain texture, and for each ICE-6G_C slice its change in height since today, its grounded and floating ice, and its sea level as small textures. The fragment shader computes terrain for the date as GEBCO plus the change, applies the same land and sea rule as the pipeline (`pipeline/src/atlas/derivations/ice6g.py`, `pipeline/src/atlas/surface.py`), shades relief and colours ice. Show the nearest slice and its actual date, as spec section 3 requires. Blending between slices is a derived estimate, so it may only appear labelled with its method (skill `uncertainty-display`). Use the internal `data/` on this machine only, and publish nothing.

It passes when:

- turning the globe holds 60 frames a second on a mid-range phone, with no main-thread task over 50 ms;
- a date change shows the new slice within one frame once its texture has loaded;
- for the same slice, the land and sea mask read back from the shader matches the pipeline's derived coastline raster, apart from cell edges that can be explained;
- first load, terrain plus one slice, stays under 1.5 MB gzip.

Also measure what the site would weigh in total: GEBCO terrain at 15 and 30 arc-seconds, and all ICE-6G_C and GLAC-1D slices in the shader's format. Record the measurements in this file under step 1. Then confirm decision D2 and choose the hosting.

### Step 2. Rewrite the spec

Write the answers to D1, D3, D4 and D5 into `docs/spec.md` (sections 1, 2, 4 and 5), and D2 into section 5 "Frontend and delivery". Replace the live feature API, the k6 load testing and production PostGIS in section 5 with static files made at release. Add `LICENSE` (GPL-3.0) and a `NOTICE.md` with World at War's section 7 attribution terms, state CC BY-SA 4.0 for the owner's content, and change MIT to GPL-3.0 in `docs/permission-requests.md`. Update the project skills that restate spec rules, and `CLAUDE.md` if commands change.

### Step 3. Renderer core (only if D2 chose the own renderer)

Grow the step 1 page into the renderer the app uses, behind a URL switch, with Cesium kept as the default until this step is done:

- GEBCO terrain in tiles loaded by viewport and zoom, both poles included;
- the flat map from the same data, with only the projection in the vertex shader changing;
- picking and the inspector, keeping the exact values read on the CPU from the Cloud Optimized GeoTIFFs (`web/src/data/sample.ts`, `httpRange.ts`), not from screen pixels;
- the compare view as two views sharing one camera;
- GLAC-1D next to ICE-6G_C;
- recovery after the GPU context is lost;
- Playwright tests that drive the renderer with real input. Compare the data sent to the GPU exactly, and compare rendered pixels only with a tolerance, because GPUs differ.

Then remove Cesium, and stop the pipeline steps that pre-draw display tiles, keeping those the inspector or exports still need.

### Step 4. World at War's map in the renderer

Port World at War's globe layer by layer:

1. atom fills, with owner colours from a small texture and fades between dates in the shader;
2. lines built from quads with round joins: borders between different owners, coasts, rivers, dashed colonial and treaty lines, the graticule;
3. relief, heat marks drawn into a longitude and latitude framebuffer and blurred once per list of peoples, marshes;
4. step areas and arrows.

Keep labels, capitals and markers in the DOM, placed from longitude and latitude, because they carry text and accessibility roles.

### Step 5. World at War's content and tools

Move World at War's `content/` and its build into this repository, under the licence chosen in D5. Make its date logic, the border timeline and the map at a date, share the chronology code and `shared/chronology-cases.json`. Its build outputs become a product in the release manifest. Port its checks: the first-load budget, preload exactness, every ink and marker kind present in every language. Move its 3000 BCE start into the atlas's single timeline.

### Step 6. Switch over

Point the World at War site at the atlas, or redirect it, and keep its URLs and storage keys working. Update the battle sites (`waw-battle-*`), which share World at War's probe and compare tools and link to it. Keep World at War's attribution, as its `NOTICE.md` requires.

## Not decided here

Hosting and CDN provider, the atlas's public URL, and when the model data can be published (it waits on the permission requests).
