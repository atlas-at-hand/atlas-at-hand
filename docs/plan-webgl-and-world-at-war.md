# Plan: own WebGL renderer, and World at War inside the atlas

Written 2026-12-14. Status: decisions D1 to D5 made by the owner on 2026-12-14. Steps 1 to 4 are done, and step 5, the last one, has begun. D2 was confirmed on 2026-12-15. The same day the owner took out the translations (part 5 of step 5) and the switch-over (step 6): World at War keeps running as its own site.

## Goal

The owner wants Atlas at hand to become 20,000 years of history of the Earth and its inhabitants, drawn with WebGL, and later to take in World at War (github.com/atlas-at-hand/world-at-war). Both projects should live in one repository with all their data.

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

Confirmed (2026-12-15): the owner ran the step 1 page on a phone, found that it works great and asked to go on. No frame times from the phone were recorded.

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
3. **Other people's data** keeps its source's terms, and products derived from it follow them. GEBCO and Natural Earth are public domain (GEBCO asks for attribution and no implied endorsement). ICE-7G_NA is CC0 and replaced ICE-6G_C on 2026-12-17, since ICE-6G_C has no licence. GLAC-1D had none either, and PaleoMIST 1.0 (CC BY 4.0) replaced it the same day. GAPSLIP is CC BY 4.0 or CC BY-SA 4.0 (its documents disagree), so its layer is published under CC BY-SA 4.0 without two regional sets that are non-commercial. Borders drafted from historical-basemaps stay GPL-3.0. The source records already hold these terms, and every product carries the terms of all its inputs.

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

#### Results (2026-12-14)

Step 3 has since replaced the test page and its textures. Each texture is a lossless WebP whose pixels hold numbers: the browser decodes it off the main thread, and the GPU turns it into half-float heights once. ICE-6G_C's Topo is relative to each slice's own sea level, so the change grid already includes sea level and needs no separate value.

| Criterion | Result |
| --- | --- |
| 60 frames a second on a mid-range phone, no task over 50 ms | **Works great on the owner's phone** (2026-12-15, by eye, without recorded figures). On an Apple M1 at a phone's canvas size (824 × 1830), 60 fps with no late frame while turning and while textures loaded, also with the CPU slowed 6 times. No task over 50 ms at normal speed. At 6 times slower there was one, of 96 ms, at startup before the globe appears. The M1 still held a median of 60 fps at 16 times as many pixels. |
| Date change within one frame | **Pass on the M1.** Always the next frame (median 17 ms) once the slice is on the GPU. |
| Mask matches the pipeline | **Pass**, for 21, 12, 5 and 0 ka. No ice class differs. On the same 5 arc-minute grid, 0.005 to 0.022% of the globe differs, and every such cell is within the textures' rounding of sea level (at most 2.8 m). Against the pipeline's 2 arc-minute raster, 0.18 to 0.27% differs, along coasts finer than 5 arc-minutes. At most 43 cells a slice (of 58 million) lie out of reach of a coast. Those above 1 m lie mostly at steep ice margins, where the model's change varies within one cell. |
| First load under 1.5 MB | **Fail as written, pass when loaded in levels.** 5 arc-minute terrain is 5.5 MB (7.0 MB as gzip), so with one slice (at most 0.33 MB) it is 5.8 MB. The page therefore draws the globe from 20 arc-minute terrain first, 0.42 MB, which makes 0.76 MB with a slice and the code, and then loads 10 arc-minutes (1.5 MB) and 5 arc-minutes. |

What the site would weigh, in the same format:

| Data | Size |
| --- | --- |
| GEBCO terrain at 30 arc-seconds, finest level only | 272 MB measured, about 390 MB with the coarser levels (estimated) |
| GEBCO terrain at 15 arc-seconds, finest level only | 850 MB measured, about 1.2 GB with the coarser levels (estimated) |
| ICE-6G_C, 48 slices | 11.4 MB |
| GLAC-1D, 261 slices | 8.9 MB |
| World at War | about 120 MB |

These sizes store heights to 1 m within 200 m of sea level and more coarsely beyond (5 m at 1000 m, 20 m at 4000 m). Whole metres everywhere would take about twice as much.

- **Hosting:** with 30 arc-second terrain the display data is about 0.53 GB, under the 1 GB limit of GitHub Pages. With 15 arc-seconds it is about 1.4 GB and needs Cloudflare R2, whose free allowance is 10 GB a month with no charge for downloads (both checked 2026-12-14).
- **Inspector:** one 2 arc-minute terrain raster of exact values is 85 MB, so one per date, as today, would be about 26 GB for both reconstructions. Step 3 must publish the base once and a raster of the change per date (0.7 MB for 21 ka), and add them when a point is inspected.

### Step 2. Rewrite the spec

Write the answers to D1, D3, D4 and D5 into `docs/spec.md` (sections 1, 2, 4 and 5), and D2 into section 5 "Frontend and delivery". Replace the live feature API, the k6 load testing and production PostGIS in section 5 with static files made at release. Add `LICENSE` (GPL-3.0) and a `NOTICE.md` with World at War's section 7 attribution terms, state CC BY-SA 4.0 for the owner's content, and change MIT to GPL-3.0 in `docs/permission-requests.md`. Update the project skills that restate spec rules, and `CLAUDE.md` if commands change.

Done 2026-12-14. The spec also gained section 6 for licences.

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

#### Results (2026-12-15)

Done. The owner tried the new map in the app and confirmed that it works, so Cesium and the steps that drew tiles are gone. Every release holds grids, and the app's default release `dev` is one. The app's main JavaScript is 106 kB compressed, where Cesium alone was 1.04 MB.

- **Projection:** each pixel works out which place it shows, so there is no mesh. The poles need no special case, and the flat map differs in that one step (`web/src/gl/shaders.ts`, and `view.ts` for the same on the CPU).
- **Terrain:** four levels of tiles from 4 arc-minutes to 30 arc-seconds, shared by every date and both reconstructions. The bases for bedrock and for ICE-6G_C store only the tiles that differ (`pipeline/src/atlas/terrain_tiles.py`).
- **Inspector:** reads the 2 arc-minute base once and adds the date's change from a raster on the model's own grid, instead of one terrain raster per date.
- **Sea-level records:** the GAPSLIP points show as before, coloured by how the chosen reconstruction fits them.

Measured on the M1, with the real data:

| Check | Result |
| --- | --- |
| Land and ice classes against the pipeline on its 2 arc-minute grid, both reconstructions at 21, 12, 5 and 0 ka (`atlas.gl_check`) | No ice class differs. 0.006 to 0.024% of the globe differs on land, and every such cell lies within rounding of sea level. |
| ICE-6G_C bedrock and ice thickness against the 1-degree source files | Bedrock matches at three points on ice sheets. Thickness is within 0.5 m at 3,000 random ice cells. |
| Turning, zooming in while tiles load, and panning at 824 × 1830 pixels (`web/scripts/measure-map.mjs`) | 60 fps with no late frame and no task over 50 ms, also with the CPU slowed 6 times. Only while loading, at 6 times slower, were there four tasks of 59 to 118 ms. |
| Date change | The next frame. |
| First load | 2.4 MB in all. The globe appears after the first 0.42 MB of terrain. |

| Data in the release | Size |
| --- | --- |
| Terrain tiles: ice surface, sub-ice and ICE-6G_C base | 398, 85 and 25 MB |
| Terrain bases for the inspector | 94 MB |
| ICE-6G_C, with bedrock and thickness | 68 MB |
| GLAC-1D | 77 MB |
| GAPSLIP records | 5 MB |
| Total | 741 MB |

With World at War's 120 MB that is about 0.86 GB, under the 1 GB limit of GitHub Pages but without much room.

On 2026-12-17 ICE-7G_NA took ICE-6G_C's place, since ICE-6G_C has no licence (`sources/ice-7g_na-vm7-1deg.yaml`). It comes at 1 degree only. The atlas interpolates it to 10 arc-minutes so no cells show, and its grids take 85 MB, against 68 MB for ICE-6G_C. `atlas.gl_check` passed for it at 21, 12, 5 and 0 ka.

The same day PaleoMIST 1.0 replaced GLAC-1D, which has no licence either. Its 12 slices from 0 to 27.5 ka, with bedrock and thickness, take 28 MB instead of 77 MB, and the terrain base it needs, GEBCO's sub-ice grid wherever GEBCO's ice floats, adds 53 MB of tiles and 2 MB for the inspector. PaleoMIST has no ice shelves, so its derivation takes today's from GEBCO, today and at slices where the model's grounding line lies at or seaward of today's. `atlas.gl_check` passed for it at 20, 15, 10, 5 and 0 ka.

### Step 4. World at War's map in the renderer

Port World at War's globe layer by layer:

1. atom fills, with owner colours from a small texture and fades between dates in the shader;
2. lines built from quads with round joins: borders between different owners, coasts, rivers, dashed colonial and treaty lines, the graticule;
3. relief, heat marks drawn into a longitude and latitude framebuffer and blurred once per list of peoples, marshes;
4. step areas and arrows (moved to step 5 on 2026-12-15).

Keep labels, capitals and markers in the DOM, placed from longitude and latitude, because they carry text and accessibility roles.

#### Results (2026-12-15)

Items 1 to 3 are built, and item 4 moved to step 5. The app has two new layers, States and borders and Peoples and migrations, and Rivers and inland water now has data. All three are on by default and show from 3000 BCE.

- **Data:** `atlas fetch` takes the 67 built files from World at War's site, and `atlas derive world-at-war-2026-12-14` turns them into one file of areas, an index, a file of peoples, and 62 files of border changes (7 MB, of which 1.4 MB compressed loads for the first date after 3000 BCE, and nothing before). Dates become astronomical years, and a year shows as it stood at its end. World at War's own repository is unchanged.
- **Areas and lines:** a worker in the browser makes triangles and lines at two levels of detail. They stay on the GPU, and a new date replaces only a small table of owners and colours, so a border shows where its two sides have different owners.
- **Peoples without a state:** each year's outlines are painted on a small picture of the world and blurred once on the GPU. With terrain on, the marks stay on the date's land, because the outlines run across bays and lakes. While the date slides, they are painted at most every 150 ms.
- **Migrations:** chevrons along the shortest way over the globe, with a light edge so that dark inks show on deep sea. World at War has no such edge.
- **Marshes and deltas:** World at War's patterns, from about 5.7 km per pixel and closer.
- **Replaced by the atlas's own:** World at War's relief picture (the terrain shades the areas) and its 10-degree graticule (the atlas draws lines every 30 degrees). With the coastline layer on, its coast for the date is drawn instead of the modern outlines of the areas.
- **Inspector and text view:** the holder of a place, the latest change there with World at War's note, the peoples around it with their notes and sources, and the lists of polities, peoples and migrations.

| Check | Result |
| --- | --- |
| Owners, polity names, dated water and treaty lines against World at War's own code, every year from 3000 BCE to 2026 | No difference in 5,026 years. |
| Peoples, migrations and marshes against World at War's own code, same years | No difference. In 404 years two peoples of almost equal size, far apart, are drawn in the other order, which changes nothing on the map. |
| Colour on the map against an independent lookup of the area and its owner, 32,194 places in six views on the globe and the flat map | No difference. |
| Turning, zooming and panning in 1900 with every layer, at 824 × 1830 pixels on the M1 | 60 fps, with at most 2 late frames of 240 while zooming. With the CPU slowed 6 times, at most 4. |
| Dragging the date through four centuries in 4 seconds | No late frame. With the CPU slowed 6 times, 11 late frames of 230 around 400 CE and 21 of 220 around 1900 (6 and 10 without peoples). |

Seen in the data, not changed: areas follow today's land, so the Netherlands of 1648 includes Flevoland, and some rivers (Mackenzie, Nile) have narrow areas of their own along them.

**Item 4, moved to step 5:** step areas and arrows belong to the steps of a war (6,482 steps in 1,358 wars), and the app has no wars until step 5 brings the content. Until then nothing would show them.

### Step 5. World at War's content and tools

Move World at War's `content/` and its build into this repository, under the licence chosen in D5. Make its date logic, the border timeline and the map at a date, share the chronology code and `shared/chronology-cases.json`. Its build outputs become a product in the release manifest. Port its check that every ink and marker kind has its look. Move its 3000 BCE start into the atlas's single timeline. Draw the step areas and arrows of wars, moved here from step 4.

It comes in four parts, each its own pull request:

1. **The project moves in.** The folder `world-at-war/` holds all of it, with its history, and the atlas builds its map data from there.
2. **Wars on the map:** a list of wars, and one war followed step by step, with its text, markers, areas, fronts and arrows, and the outcome. Every ink, marker kind and area style must have its look.
3. **Names on the map:** labels, capitals and polity names.
4. **Ways in:** countries, commanders with their journeys, search, and links.

#### Results of part 1 (2026-12-15)

- **The folder** came in as a merge, so its 305 commits are part of this repository's history, and later commits can still be taken in with one command (`CLAUDE.md`). It is byte for byte World at War's `main` at 3942088d, except that `package.json` no longer sets git hooks, which would have changed the atlas's. The history adds about 49 MB to a full clone.
- **World at War stays the place to edit** its content, because its live site is built there. The atlas copy only takes changes in.
- **`atlas derive world-at-war`** runs World at War's checks and build, then writes the same files as before. The download of its site is gone.
- **Checks:** World at War's own build and tests run in CI. A new test compares the atlas's owners, names, dated water, marshes, treaty lines, peoples and migrations with World at War's code in all 5,026 years, and fails on a planted error in owners, water or peoples.
- **Licence:** as decided in D5, the owner's content in the folder is also offered under CC BY-SA 4.0, and the borders stay GPL-3.0 (`NOTICE.md`).

Known limits of the copy: World at War's `tools/compare.mjs` expects its project at the root of a repository, and CI does not yet rebuild the areas from Natural Earth, which World at War's own CI does.

#### Results of part 2 (2026-12-15)

- **The app has a Wars layer**, on by default. It lists the wars of the selected year (2,307 in all). A war opens with its first step. Each step moves the map to its view and shows its text, facts, markers, arrows, areas and fronts, and a legend in the war's own words. The outcome shows the land that changed hands. The 949 wars without steps show their summary and sources.
- **A step shows the borders of its own day**, not the end of its year. World at War's dates are therefore stored with month and day: 1648.1024 is 24 October 1648. A test compares borders, water, peoples and the sides' names in all 6,482 steps with World at War's own code, and finds no difference.
- **Looks:** a test checks that every ink, marker kind and area style in World at War's lists has a look in the atlas.
- **Differences from World at War:** a marker's name moves to another side, or waits until its marker is pointed at, when names would overlap. Arrows have a light edge, since the atlas's deep sea is dark. Sea-level dots are hidden while a war is open (and gone since part 3).
- **Speed:** following six steps of the Second World War at a phone's size stays at 60 frames a second on the Mac, also with its CPU slowed four times.
- **Size:** 32 MB of war files, one per war. The list is 54 KB compressed.
- **Links:** `war=` and `step=` name the open step. Changing the date closes the war.

Left for part 4: a link with `war=` but no camera should go to the step's view, and the browser's back button should leave a war.

#### Results of part 3 (2026-12-15)

- **The app has a Names and capitals layer**, on by default: states under the name of the date, peoples, regions, seas and passes, and 1,606 capitals with their dates. A state's name goes where it has most room in the part of the state on screen. A step of a war shows the names of its own day, with the capitals of its sides first.
- **Capitals:** a click on one says whose it is, and the text view lists them all. One that several states shared names each.
- **Checks:** capitals, regions and seas equal World at War's own code in all 5,026 years and all 6,482 steps.
- **Differences from World at War:** a ring shows only with its name, and none on the whole globe, so the map has no unexplained dots. On the whole globe only oceans among the seas have names. A large people's name keeps off smaller peoples inside it. A region with the same name as its state shows it once. Names of seas are light, since the atlas's sea is dark.
- **Drawn on a canvas, not in the DOM** as planned in step 4. Each name is drawn once as a picture that then only moves. The inspector and the text view carry the same names for screen readers.
- **Speed**, at a phone's size with the CPU slowed four times: turning, panning and dragging the date stay at 60 frames a second. Following six steps of the Second World War has 9 late frames of 696, against 6 of 712 without names.
- **Size:** 224 KB of names.

With it came two changes the owner asked for:

- **Sea ice**, as a layer of its own, on by default. It shows ice that lasts through the summer, so the Baltic stays open. There are two snapshots, and each date shows the nearer one with its own date: the Last Glacial Maximum (GLOMAP) and the median of 1981 to 2010 (NSIDC Sea Ice Index). Nothing is reconstructed between them, which the layer's text says. Both sources allow publishing.
- **The sea-level dots are gone** from the map. The records are still in the inspector for a clicked place.

Then the owner asked for a map that shows what the land looked like, as closely as possible, in place of the height colours:

- **The app has a Landscape layer**, on by default: NASA's satellite picture of 2004 without the sea, plus the change in colour since each date. The change comes from the climate and vegetation of Beyer et al. 2020, every 1,000 years: a place takes the mean colour of the 40 places today that are most like it. Coast, sea and ice come from the chosen reconstruction. Both sources allow publishing.
- **The list of layers** is folded away behind one line at the bottom of the panel, since the defaults suit most visitors. Heights and coastlines are last in it and off by default. Heights take the landscape's place when switched on.
- **Over the landscape**, states are a light veil with pale borders, peoples' marks are softer and names are light. Ice edges are rounded, since the corners of the models' one-degree cells are no evidence.
- **It is an estimate**, and the layer says so. Two gaps are known. Today's reservoirs are in the picture at every date. Land that the sea covers today has smooth, estimated colours.
- **The green Sahara** came later, since the climate model keeps the Sahara a desert 11,000 to 5,000 years ago. Its place comes from pollen of 6,000 years ago (NAMPHORA and BIOME 6000): each sample takes the colour of today's places whose pollen is most like it. Its timing comes from the dated pollen sites of the Sahara with plants of the Sahel or the Sudan. Lake Chad fills its old basin up to its highest shore, at 325 m, from 11,500 to 5,500 years ago. It first came from a hand-drawn map of 1998 and a database of dated lakes, which NOAA publishes without a licence, so those were replaced. The pollen gives a coarser and less green Sahara than that map, with no savanna north of 14 N.
- **The larger Sahara of the ice age** came after that, since the same model keeps the desert's southern edge where it is today. Until 15,000 years ago its rain and plants are moved 4 to 6 degrees south between the Atlantic and the Nile, by as much as dust in sediment cores shows. The source allows publishing.
- **Farmland and towns** (HYDE 3.3) came next. Where today's farmland came later than the date, a second grid per date (`wild.webp`) takes the place of the picture, fields and all, with what would grow there. Its colours come from today's places with hardly any farmland, and where trees grew they are no paler than the woods still standing nearby. The last 1,500 years have eight more dates, since farmland spreads much faster than the climate changes.
- **Ice-age Europe** came next. The climate model grows forest over most of Europe and western Siberia in the ice age, where pollen shows open steppe with about 15 % trees. Pollen sites (Kern and others 2025, LegacyVegetation, BIOME 6000) now say how much of the model's forest stays from 22,000 to 10,000 years ago, and the rest takes the colour of today's treeless land with the same warmth and rain. How open ice-age Europe was is still debated: other methods find up to a third of it wooded. Few sites lie in eastern Europe, and hardly any near the Urals.
- **Reservoirs** (Global Dam Watch) are out of the picture on dates before their dams: about 4,900 of them, such as Lake Nasser, Lake Volta and those of the Volga, with the overflow lakes of Toshka and Aydar. Natural lakes with a dam at their outlet stay. The landscape has dates at 1900, 1950 and 2004, and a year shows the nearest one, so a dam of 1970 shows from about 1977. Reservoirs under 2 square kilometres and those without a known year or height stay at every date.
- **Checks:** the land and ice masks equal the pipeline's, as before. The shared renderer case has a small landscape.
- **Speed**, at a phone's size with the CPU slowed four times: turning, zooming, panning and dragging the date have no late frames. Following six steps of the Second World War has 8 of 699. The first load is 7.7 MB.
- **Size:** 20 MB for all dates.

#### Results of part 4 (2026-12-15)

- **The search** finds today's countries, the commanders, wars and steps of wars by the start of their words, without regard to accents, and coordinates as before. An empty search lists the commanders and the countries. Its names load when a reader comes to it, at most 0.3 MB compressed. Capitals of all times, regions and waters were added afterwards, from the names already on the map. Towns that were never a capital are not in it. Ancient capitals such as Babylon, Carthage and Rome came with World at War's own update of 15 December 2026. States of all times and their earlier names came last: choosing one keeps the date if the state was there, and otherwise goes to when it was largest. Some ancient states still lack a capital.
- **A country or a commander has a page** with its wars in order of time, and for a commander a summary and the trips between wars. From there a reader follows all the steps as one story. A war links to its countries and commanders.
- **A journey** is drawn as World at War draws it: solid by land, dashed by water, with a movement the way the commander went, which stands still for readers who want less motion. The names of the map make room for it.
- **Links** hold the story and its step. A link that names only a story, such as `?war=great-northern-war`, goes to its place and date. The back button leaves a story, and turning steps adds nothing to the history. The address changes at most four times a second, because browsers refuse more.
- **The credits** stand behind a button on a phone, and in full on larger screens.
- **Checks:** the order of steps equals World at War's own code for all 210 countries and 11 commanders (`worldAtWar.test.ts`). At a phone's size with the CPU slowed four times, no frame is late while a journey shows, at rest or while the map moves.

## The city of Rome (2026-12-16)

Added after the plan, at Mats's request. Zooming in on Rome, or "Go to Rome" in the panel, leads down to the city, which stands in 3D as it looked in the chosen year, from huts in 1000 BCE to today.

- **What is known:** 172 landmarks are placed and sized by published figures, and each says whether it stands, is known from excavation, or is debated. Today's streets and house outlines are OpenStreetMap's, the ground is TINITALY's, and the census of 2011 says how old the homes of each small area are.
- **What is estimated:** every ordinary house of the ancient city is made up, inside outlines of the city drawn by hand for 14 dates. Today's houses outside the old centre have years that are right for their area and not for the single house. The ground is today's at all dates, except that it is levelled under large landmarks, so the ancient city stands some metres too high in the valleys. The panel says so under "What is known and what is estimated".
- **Speed** on an M1 while the map turns: 56 frames a second at a phone's size, and 43 on a large sharp screen. While the map moves, the city has fewer pixels on large screens. It has not been measured on a real phone.
- **Size:** 14 MB on disk for all dates, of which a view loads only the tiles it sees.
- **Licence:** the houses, streets and trees follow OpenStreetMap's ODbL (`NOTICE.md`).

## The city of Constantinople (2026-12-16)

The second city, built like Rome and from the same code: Byzantium from 660 BCE, Constantinople from 330, Istanbul from 1930, in 29 stages.

- **What is known:** 145 landmarks are placed and sized by published figures, and 368 lesser mosques have the place and size they have today. Today's streets, house outlines and shore are OpenStreetMap's.
- **What is estimated:** every house of the Greek and Byzantine city is made up, as many in each quarter and century as it is thought to have had. The wooden houses of the Ottoman city stand on today's lots, inside outlines drawn by hand for 8 dates. Outside the old towns, houses share out over the years as the built ground that satellites saw grew there since 1975. The shore is today's without the land won from the sea, drawn by hand for 6 dates. The ground is estimated from a model of roofs and treetops.
- **Speed** on an M1 while the map turns: 55 frames a second at a phone's size, and 37 on a large sharp screen. It has not been measured on a real phone.
- **Size:** 20 MB on disk for all dates.

## The city of Paris (2026-12-16)

The third city, and the first of about ten historic capitals that Mats chose to have in depth: after Paris come London, Athens, Cairo, Beijing, Baghdad, Moscow, Delhi, Mexico City and Tokyo, one after another. The other capitals stay as names on the map. Paris runs from 1000 BCE to today in 31 stages.

- **What is known:** 140 landmarks are placed and sized by published figures. The houses inside the toll wall stand on the plots and around the yards of the maps of 1810 to 1836 (ALPAGE), and the city's edge, walls, streets and river follow maps of it from 1300 on. Today's houses, with their heights and the period most were built in, are Apur's.
- **What is estimated:** what the houses before 1800 looked like and when each was built. The Roman and early medieval houses are made up inside outlines drawn by hand, and so are the villages around. In the suburbs few of today's houses have a known year, so most take one from their period or their nearest neighbour. Houses built after 1836 and since torn down are missing.
- **Speed** on an M1 while the map turns: 44 frames a second at a phone's size, and 32 to 34 on a large sharp screen. It has not been measured on a real phone.
- **Size:** 29 MB on disk for all dates, more than the 20 MB of Constantinople, since Paris has the most houses.

## The city of Athens (2026-12-16)

Athens with Piraeus, from the old citadel of 1000 BCE to today, in 31 stages.

- **What is known:** 107 landmarks are placed and sized by published figures, most of them on their own remains in OpenStreetMap. Today's streets, shore and most house outlines are OpenStreetMap's. In the western suburbs, where it has few, most are Microsoft's, by way of Overture Maps.
- **What is estimated:** every house before 1834 is made up, as many in each quarter and century as it is thought to have had, in Piraeus along straight streets. The ancient walls are drawn by hand from what is generally known. From 1834 on, houses stand on today's lots from the year that outlines drawn by hand for 7 dates reach them, and most give way to flats between 1950 and 1992. Outside the outlines they share out over the years as satellites saw the built ground grow. The ground is estimated from a model of roofs and treetops, and the rock of the Acropolis from spot heights. The ancient shore at Phaleron lay farther inland than it is drawn.
- **Speed** on an M1 while the map turns: 48 frames a second at a phone's size, and 36 on a large sharp screen. It has not been measured on a real phone.
- **Size:** 25 MB on disk for all dates.

## The city of London (2026-12-16)

The fifth city, from 1000 BCE to today in 31 stages.

- **What is known:** 210 landmarks are placed and sized by published figures. Today's streets and house outlines are OpenStreetMap's. Colouring London, a project that volunteers and the Alan Turing Institute made, knows the year of 542,000 buildings in the area, mostly from the first old map that shows each, and the Council Tax statistics say how many homes of each small area come from which years.
- **What is estimated:** what every house that is gone looked like and when it was built. From the 10th century on they stand in rows along today's streets, inside the edge of the town drawn by hand for 12 dates, and end in the fire of 1666, the Blitz, or with the first of today's houses that takes their ground. The Roman and Saxon towns are made up inside outlines. The Thames before its embankments is widened by hand for 9 dates. The ground comes from a grid of 50 metres, since the finer one of the Environment Agency refused every request.
- **Speed** on an M1 while the map turns: 42 to 49 frames a second at a phone's size, and 30 to 38 on a large sharp screen. It has not been measured on a real phone.
- **Size:** 28 MB on disk for all dates.

## The city of Cairo (2026-12-16)

One of the same ten, with the pyramids of Giza and ancient Heliopolis. It runs from 2700 BCE to today in 31 stages, through Babylon, Fustat, al-Askar, al-Qata'i and al-Qahira.

- **What is known:** 124 landmarks are placed and sized by published figures, and 101 lesser mosques have the place and size they have today. Today's house outlines are those of Overture Maps, since OpenStreetMap has few houses here, and the streets and the river are OpenStreetMap's.
- **What is estimated:** every house from before our time is made up, as many in each quarter and century as it is thought to have had. Few of today's houses have a known height or year, so most take them from satellites: the mean height of their hectare in 2018, and the growth of the built-up ground since 1975. In the old quarters, made-up houses stand on where today's outlines show none. The Nile's earlier courses are drawn by hand. That it ran further east, and that a branch passed below the pyramids, is known, but not exactly where. The valley and its fields are green all year, since the atlas has no seasons, and the texts tell of the flood.
- **Left out:** a map of medieval Cairo by the DigCai project, whose licence forbids commercial use.
- **Speed** on an M1 while the map turns: 56 frames a second at a phone's size, and 38 on a large sharp screen. It has not been measured on a real phone.
- **Size:** 21 MB on disk for all dates.

## The city of Baghdad (2026-12-17)

One of the same ten, on both banks of the Tigris. It runs from 750 to today in 30 stages, through the round city of al-Mansur, the caliphs' palaces on the east bank, the Mongol sack of 1258, the Ottoman town and the capital of Iraq.

- **What is known:** 76 landmarks are placed and sized by published figures or by their outlines in OpenStreetMap, and 31 lesser mosques have the place and size they have today. Today's house outlines are those of Overture Maps. Most were drawn by Microsoft's programs, which cut many houses into pieces, and the pieces are joined again. The streets, the river and the lakes are OpenStreetMap's.
- **What is estimated:** little of the caliphs' city survives and little has been dug, so most of it is drawn from medieval descriptions and the plans that historians made from them. Where the round city stood is debated. It is drawn between the place that the encyclopedias give and the river, and it may have lain a kilometre or more away. The accounts tell of two rings of houses inside its walls, around an open court, but not how wide they were. The canals, the quarters and the palaces of the caliphs can be wrong by hundreds of metres, and the palaces' buildings are plain boxes of a likely size. The widths of the canals are not known. The Isa and the Sarat, which boats used, are drawn wide enough to read as water from far away, and the smaller canals are left out. Today's houses spread outward between hand-drawn outlines of the city in 1880, 1910, 1930 and 1950. Every house from before our time is made up. The Tigris is drawn in today's bed at all dates, though its banks moved in places. Most of today's houses take their height and year from satellites. There are fewer landmarks than in the other cities, since few buildings before 1900 are known well enough to draw.
- **Left out:** the German plan of 1917 to 1918 and the sheets of the Survey of India, whose licences are unclear, and Ctesiphon, 35 kilometres down the river and off the ground.
- **Speed** on this Linux computer's graphics card while the map turns over today's city: 60 frames a second at a phone's size and on a large sharp screen, with 2.3 milliseconds of drawing a frame and 3 to 4 million triangles. It has not been measured on an M1 or a real phone.
- **Size:** 26 MB on disk for all dates.
## The city of Mexico City (2026-12-17)

One of the same ten, with Tenochtitlan and Tlatelolco on their islands in Lake Texcoco. It runs from 1200 BCE to today in 27 stages, through the founding in 1325, the city of 1519, the siege of 1521, the colonial city, the flood of 1629, the draining of the valley and the growth of the 20th century.

- **What is known:** 113 landmarks are placed and sized by published figures, 44 of them by their OpenStreetMap outlines. Today's house outlines are those of Overture Maps, and the streets and today's water are OpenStreetMap's. The ground is INEGI's model of the bare ground at 5 metres.
- **What is estimated:** the lake's shore in each of 24 ages, the islands, the chinampas with their ditches, the causeways and the dikes are drawn by hand after published maps and can be wrong by hundreds of metres. The causeways' bridges stand at even distances, since where they were is not known. The towns on the shores are drawn as large and as long as their importance suggests, which is a guess. The lake at its largest is where INEGI's ground lies below 2,237 metres, but the old bed has sunk by up to about 9 metres since 1900, so it is drawn level at 2,230 metres. Today's houses spread outward between hand-drawn outlines of the city in 1880, 1910, 1930 and 1950. Every house from before our time is made up, as many in each quarter and century as it is thought to have had, and the Spanish grid stands where the Mexica one did. The years by which the Spaniards had razed the two great temples, 1525 and 1527, are rounded guesses. Most of today's houses take their height and year from satellites, as in Cairo. How many people lived in Tenochtitlan in 1519 is unknown; estimates run from 100,000 to 400,000.
- **Speed** on a Linux computer with a graphics card while the map turns: 60 frames a second, with 1.8 ms of drawing a frame at a phone's size and 3.4 ms on a large sharp screen, about 3 million triangles. Cairo there takes 2.0 and 2.4 ms. It has not been measured on an M1 or a real phone.
- **Size:** 28 MB on disk for all dates, most of it the 709,000 houses of today.

## The city of Delhi (2026-12-17)

One of the same ten, with the cities that were built one after another between the Ridge and the Yamuna. It runs from 1000 BCE to today in 28 stages: Lal Kot, Qila Rai Pithora, Siri, Tughlaqabad, Jahanpanah, Firozabad, Purana Qila, Shahjahanabad and New Delhi.

- **What is known:** 125 landmarks are placed and sized by published figures, and 36 lesser mosques have the place and size they have today. The walls of Lal Kot, Tughlaqabad's citadel, the Red Fort and a stretch of Shahjahanabad's are OpenStreetMap's. The palace in the Red Fort before 1857, with its courts, gardens, channels and streets, follows a public-domain plan in Murray's handbook of 1911, fitted to the halls that stand to about 15 metres. Today's house outlines are those of Overture Maps, mostly from Google Open Buildings, and the streets and the river are OpenStreetMap's.
- **What is estimated:** no open map of the old cities was found, so the lost walls of Qila Rai Pithora, Siri, Jahanpanah, Tughlaqabad and Shahjahanabad, the outlines of the towns and how full they were in each century are drawn by hand after what stands and after general knowledge. Every house from before our time is made up. The Yamuna's course from 1866 to 1930 follows a map of about 1911, which shows its bed still at the Red Fort's walls. Its earlier courses, and the sizes and ends of the old tanks, are guesses. The 60 villages stand where urban villages of the same name are today, but which there were in each century and how large they were are guesses. Few of today's houses have a known height or year, so most take them from satellites. In the Red Fort, the rooms around the courts and the houses of the household and the women's palaces are laid out by rule, and today's buildings in the fort take years by their size: the large ones 1859 to 1865, those of 250 to 600 square metres the army's years to 1945, and the small ones 1950 to 2005.
- **Known flaws:** Tughlaqabad lies 11 km from the city's middle, where its ground fades into the atlas's landscape. The fields of that landscape show through the lake of 1324 as faint straight lines. From 25 km up, the colour of the state that held Delhi tints the whole view, so years differ in colour.
- **Left out:** the map of Shahjahanabad of the 1840s that a historical GIS project traced, which is not published, and declassified satellite pictures, which are not free.
- **Speed** on a Linux desktop with a graphics card, while the map turns: 60 frames a second at a phone's size and on a large sharp screen, with up to 2 million triangles drawn in under 2 ms a frame. It has not been measured on an M1 or a real phone.
- **Size:** 22 MB on disk for all dates.

## The city of Beijing (2026-12-17)

One of the great capitals, from the town of Ji in 1045 BCE to today in 29 stages, through Youzhou, the Liao's Yanjing, the Jin's Zhongdu, Kublai Khan's Dadu, and the Beijing of the Ming and the Qing.

- **What is known:** 108 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap. The walls of the Ming follow today's moats and second ring road, and the moats that are covered today follow their culverts. Today's house outlines are those of Overture Maps, most of them drawn from satellite pictures by Shi and others, and the streets and lakes are OpenStreetMap's.
- **What is estimated:** every house from before our time is made up, as many in each quarter and century as it is thought to have had, as courtyard houses between today's named lanes. Villages lie where today's place names keep old village names, strung along the nearest road or stream; their number, size and shape are guesses. Far from the middle, small outlines of today are left out to keep the files small. The walls of Ji, Youzhou and Zhongdu are drawn by hand; where Ji lay is debated. Few of today's houses have a known height or year: the halls of the palace and the great temples take the year of their precinct, three in ten low houses of the lanes stand since before 1949, and elsewhere the years come from outlines drawn by hand for 4 dates and from satellites. The ground is today's, so Jingshan and the island of Beihai stand before they were piled up.
- **Speed** on a Linux machine with a desktop graphics card while the map turns: 60 frames a second at a phone's size and on a large sharp screen, with 3.1 to 3.4 million triangles. It has not been measured on an M1 or a real phone.
- **Size:** 22 MB on disk for all dates. Deriving takes about 4 minutes.

## The city of Moscow (2026-12-17)

One of the same ten, from 1000 BCE to today in 30 stages: the hillfort, the wooden, white and red Kremlins, Kitai-gorod, the White City and the Earth City, the fires of 1571 and 1812, the plan of 1935 and the towers of the 1950s.

- **What is known:** 119 landmarks are placed from OpenStreetMap and sized by published figures, among them the Kremlin's 20 towers, Saint Basil's, the Seven Sisters, Shukhov's tower and the television tower. 412 lesser churches have their place and size from the map. Today's streets and 85,000 house outlines are OpenStreetMap's, and two thirds of the houses have their floors there.
- **What is estimated:** every house that is gone. Log houses, and from 1700 plastered ones, stand along today's streets from the year the town reached a place, which is drawn by hand for ten dates, and the great fires end them. Large blocks of today are crossed by made-up lanes, and sheds and gardens with trees fill the yards behind the houses. The rings of walls follow today's ring roads, and the earlier walls of the Kremlin stand 8 and 25 metres inside today's, which is a guess. The Neglinnaya, its ponds and the moat are drawn by hand. Most of today's houses have no year in the map and take one from rules and satellites.
- **Speed** on a Linux computer with a graphics card while the map turns: 60 frames a second, the most the screen shows, at a phone's size and on a large sharp screen, with 3.5 to 4 ms of work a frame. The towns of 1800 and 1900 have 8 to 9 million triangles in view, more than twice today's. It has not been measured on an M1 or a real phone.
- **Size:** 29 MB on disk for all dates, as much as Paris.

## The city of Xi'an (2026-12-17)

One of the great capitals, from the village of Banpo in 4800 BCE to today in 32 stages, through the Epang Palace of the Qin, Han Chang'an, the Sui and Tang city of Daxing and Chang'an, the small town of 904, the Ming walls of 1370, the Manchu city and the city of today.

- **What is known:** 57 landmarks are placed and sized by published figures, 19 of them on their outlines in OpenStreetMap, among them the two pagodas, the Bell and Drum Towers and the gates of the Ming walls. The Ming walls follow OpenStreetMap's outline of them. The plan of the Sui and Tang city is laid out from its published sizes between the lines that can still be found: Zhuque Street, the south wall of the Imperial City under the Ming wall, the parks on the Tang walls and the walls of the Daming Palace. Today's house outlines are those of Overture Maps, most of them drawn from satellite pictures by Shi and others, and the streets and water are OpenStreetMap's.
- **What is estimated:** the Tang wards and streets are spaced evenly between those lines, so a ward can be off by a hundred metres or more. The walls of Han Chang'an, its palaces, markets and pools, and the Wei's course in the Han are drawn by hand after published plans and can be off by a few hundred metres. Every house from before our time is made up, as many in each quarter and century as it is thought to have had. In a ward that was not full they stand along its lanes first, and the precincts of the temples around the two pagodas are rectangles of a guessed size. The outlines of today cover about two thirds of the ground that GHS-BUILT-S sees built on, so in the hectares where they hold less than four tenths of it, about 200,000 houses are laid out by rule, and the ground between the blocks is paved from the year the satellites first saw it built on. Villages stand where today's place names keep old village names, and their number, size and shape are guesses. Few of today's houses have a known height or year, so most take them from satellites and from hand-drawn outlines of the growing city. The ground is today's, a few metres above the ground of the Tang city.
- **Speed** on a Linux desktop with a graphics card while the map turns: 60 frames a second, 1.9 ms a frame at a phone's size with 3.6 million triangles, and 2.0 to 2.3 ms on a large sharp screen with 3.8 to 4.3 million. It has not been measured on an M1 or a real phone.
- **Size:** 23 MB on disk for all dates. Deriving takes about 9 minutes, most of it today's houses.

## The city of Vienna (2026-12-17)

One of the great capitals, from the villages of the Bronze Age in 1000 BCE to today in 29 stages, through the Roman camp of Vindobona, the town of the Babenbergs, the two Ottoman sieges, the fortress with its glacis, the Ringstrasse, the Gründerzeit and the council housing of Red Vienna.

- **What is known:** 113 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap. The City of Vienna publishes much of its past as open data, and the city draws on it: the period, type and height of each of today's buildings, the cadastre of 1829 with every house, garden and stream, the bastions and outworks before 1858, the medieval walls, the Roman areas and roads, and the dated finds of the archaeologists. The Danube before its regulation is the cadastre's.
- **What is estimated:** the year of a building of today within its period, for four in five of them. Every house before 1829 is one of the cadastre's houses or is made up: the cadastre's houses stand from the year the town is thought to have reached their place, and outside the walls they burn in the sieges of 1529 and 1683. The Roman camp and town, the suburbs cleared for the glacis and the prehistoric villages are laid out by rule, as full as each is thought to have been. Houses of the 19th century that are gone are drawn only where a later house stands among older ones, and those replaced from 1946 to 1962 end in the bombing of 1944 and 1945. The villages outside the city's border are round patches around their oldest houses. The ground is today's.
- **Speed** on a Linux machine with a desktop graphics card while the map turns over the old town today: 60 frames a second at a phone's size (3.8 million triangles) and on a large screen (5.0 million). It has not been measured on an M1 or a real phone.
- **Size:** 19 MB on disk for all dates. Deriving takes about 4 to 5 minutes, with today's houses and the town before 1829 made in forked processes.

## The city of Tokyo (2026-12-17)

One of the same ten, with Edo before it. It runs from 1000 BCE to today in 28 stages, from the shell mounds of the Jōmon to the castle town of the Tokugawa shoguns and the city of today.

- **What is known:** 110 landmarks are placed and sized by published figures. Inside the 23 wards, today's buildings have their outlines and measured heights from PLATEAU, the 3D city model of the Ministry of Land, Infrastructure, Transport and Tourism. Beyond them, the outlines and the streets are OpenStreetMap's.
- **What is estimated:** no building in PLATEAU or OpenStreetMap has a year, so all of today's take one by rule from their height and kind, the edge of the town drawn by hand for 12 dates, the land won from the bay and the fires of 1945. Every house before today's is made up: rows of shops in the townspeople's quarters, lots with long houses and a hall in the warriors' estates, and rows of wooden houses after them, ended by the fires of 1657, 1923 and 1945. Beyond about 3.3 km from the palace, away from Asakusa and Shiba, low blocks on the ground of today's houses stand for the older ones. More than 3.8 km out, today's low houses close together are joined into blocks. Small pieces of land in the bay that are not drawn one by one become land in 1965. The shore, the canals and the moats are drawn by hand for 17 dates.
- **Left out:** the elevation model of the Geospatial Information Authority of Japan, which is finer than Copernicus. Under the Survey Act, publishing what is derived from it may need the authority's approval, and that is not clear enough. The ground does not show that the delta has sunk by up to four metres since 1900.
- **Speed** on this Linux machine's graphics card while the map turns over the middle: 60 frames a second at a phone's size and on a large sharp screen, with 1.7 to 2.6 milliseconds of drawing a frame. Edo in 1850 has the most triangles, 5.5 to 6 million, against 3.3 to 3.8 million today. It has not been measured on an M1 or a real phone.
- **Size:** 28 MB on disk for all dates, more than the 20 MB aimed at, since Tokyo has the most buildings. Deriving takes about 5 minutes.

## The city of Kyoto (2026-12-17)

One of the great capitals, from the valley of the Hata in 603 to today in 31 stages, through Nagaoka-kyō, the grid of Heian-kyō, the medieval towns of Kamigyō and Shimogyō, Hideyoshi's city inside the Odoi, and the fires of 1708, 1788 and 1864.

- **What is known:** 101 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap. The plan of Heian-kyō follows the widths that the Engishiki of 927 gives, placed on today's streets of the eastern half, which follow it to within 25 m. Today's buildings in the city of Kyoto are PLATEAU's, with heights measured from the air; outside the city they are OpenStreetMap's.
- **What is estimated:** every house from before our time is made up, as many in each quarter and century as it is thought to have had: mansions with halls and corridors or houses of commoners on the blocks of Heian-kyō, medieval houses on the fronts of the old blocks, and machiya between today's lanes after Hideyoshi. Wards and towns fill and empty in patches from smooth random fields, and a town thins out at a wavy edge and along the roads out of it; where its gardens and fields lay, and how far it reached, are guesses. A street of the old plan shows while houses stand beside it, so the empty west keeps none. Burned houses stand again from the year after a fire, about half of them then. The precincts of 27 temples and shrines hold trees and no houses from their founding, as thickly as guessed. Which blocks held mansions, how full each ward was, and the western half, which is mirrored from the east, are guesses. The palace's halls stand where digs and old plans put them, but their look is a reconstruction. The Odoi can be off by 100 to 200 m, the Ogura pond by a few hundred, and the rivers keep today's beds. Villages lie where today's place names keep their names. The fires' areas are rough. The straight lower course of the Tenjin river is taken as dug around 1950. About one in three low wooden houses of the old city stands since before 1945, by rule; elsewhere today's buildings take their years from the precincts of temples and palaces, hand-drawn outlines for 4 dates, and satellites. Far from the middle, small outlines are left out. The woods of the hills are today's at every date. The Byōdō-in at Uji lies 13 km from the middle, at the edge of the ground, where the city fades into the map.
- **Left out:** the 5 m elevation model of Japan's Geospatial Information Authority, which needs leave under the Survey Act to publish anything derived from it.
- **Speed** on a Linux machine with a desktop graphics card while the map turns: 60 frames a second at a phone's size and on a large sharp screen, with 2.2 to 3 milliseconds of drawing a frame and 4.7 to 8.2 million triangles (the most in 1700, when the old houses and today's woods are all drawn). It has not been measured on an M1 or a real phone.
- **Size:** 27 MB on disk for all dates. Deriving takes about 4 minutes.

## The city of Isfahan (2026-12-17)

One of the great capitals, with Jay and Yahudiyya, the Friday Mosque of the Buyids and Seljuks and the Safavid city of Shah Abbas around Naqsh-e Jahan Square and the Chahar Bagh. It runs from 300 to today in 29 stages.

- **What is known:** 53 landmarks are placed and sized by published figures, many by their OpenStreetMap outlines, and 136 lesser mosques have the place and size they have today. The five old bridges stand where they stand today, with their published lengths. Today's streets and the river bed are OpenStreetMap's, and so are about 13,000 house outlines.
- **What is estimated:** OpenStreetMap maps only a small part of today's houses, Overture Maps holds no more there, and Microsoft's outlines leave Iran out, so most of today's houses are laid out by rule on lots between the mapped streets, as many as GHS-BUILT-S says are built up and as high as GHS-BUILT-H says. Each stands on the north of its lot with its yard to the south. No single one is evidence of a house in that place. The walls of Jay, the Buyid wall of the city and the citadel of Tabarak are drawn by hand after the plan of 1924 and written sources, and Jay's round wall is a guess around the mound of Tappeh Ashraf. The royal precinct, its gardens and those of the Chahar Bagh, Hezar Jarib, Saadat Abad and Farahabad are drawn after old plans fitted by eye, and Haft Dast, Ayeneh Khaneh and Farahabad's palace have estimated plans. The gardens and orchards between the old houses are placed by a smooth random field, fewer near the bazaar and the Friday Mosque and more towards the walls, and Jay's are more common away from its middle. Tappeh Ashraf is drawn as a worn mound of its mapped size. The 70 villages stand where neighbourhoods of the same name are today; their sizes and first years are guesses. The towers for pigeons stand where OpenStreetMap maps them, and the others are placed by chance near the villages. The river is drawn flowing until 2000, low from 2003 to 2006 and dry in the other years since; the years in which it ran low or dry before are not known. The bed's corners are rounded; its bend and widening near Si-o-se-pol are OpenStreetMap's. The years of today's bridges after 1950 are estimates.
- **Left out:** GlobalBuildingAtlas, whose own outlines are CC BY-NC, and the 1:2,500 survey of 1963 on Archnet, whose licence is not stated.
- **Known flaws:** around the year 1000 the walled city fills lot by lot at random, so its houses stand apart with much open ground between them. Most of today's houses are made up, and from close by their rows are more regular than the real lanes. From 20 km up the plain takes the duller colour of the atlas's landscape.
- **Speed** on a Linux desktop with a graphics card, while the map turns: 60 frames a second at a phone's size (1.8 ms, 3.4 million triangles) and on a large sharp screen (2.5 ms, 4.4 million). It has not been measured on an M1 or a real phone.
- **Size:** 17 MB on disk for all dates. Deriving takes about 5 minutes.

## The city of Cusco (2026-12-17)

The capital of the Inca in its high valley, from the farmers of Marcavalle in 1000 BCE to today in 30 stages: the Killke town, Pachacuti's city of walled compounds, the arrival of the Spaniards in 1533, the siege and fire of 1536, the earthquakes of 1650 and 1950, the railway, and the city that fills the valley floor today.

- **What is known:** 74 landmarks are placed from OpenStreetMap and published accounts and sized by published figures where they exist. The zigzag walls of Sacsayhuamán follow OpenStreetMap's line of their foot. Today's streets and rivers are OpenStreetMap's, today's house outlines Overture Maps', and the ground is Copernicus's model at 30 metres.
- **What is estimated:** every house that is gone. Before the Inca, farms of two to eight round and oblong houses gather in hamlets on a loose grid, more of them near the streams, each with a corral and a path of earth to its nearest neighbour. Walled compounds with rooms under thatch fill the blocks of the Inca city, and patio houses on their walls follow after 1534, as many in each quarter and century as it is thought to have had. Where the Inca palaces stood and how large they were follows the chroniclers, who differ, and the size of a block. The courses of the Saphy, the Tullumayo and the winding Huatanay before they were covered or channelled are drawn by hand. The terraces follow today's lines of equal height in hand-drawn areas, so their number and line are a guess. Most of today's houses take their year and height from satellites.
- **Known flaws:** the burned walls of 1536 to 1560 look much the same everywhere. The paths between the hamlets are straight across the slopes, not along them.
- **Speed** on a Linux computer with a graphics card while the map turns: 60 frames a second at a phone's size and on a large sharp screen, with 1.3 to 2.5 ms of drawing a frame and up to 2.3 million triangles. It has not been measured on an M1 or a real phone.
- **Size:** 8.5 MB on disk for all dates. Deriving takes about 2 minutes.

## The city of Damascus (2026-12-17)

One of the great capitals, at the foot of Mount Qasioun, where the Barada leaves its gorge and spreads over the Ghouta in canals. It runs from 1000 BCE to today in 30 stages, through Aram-Damascus and its god Hadad, the Hellenistic grid, the Roman city with Straight Street and the Temple of Jupiter, the Umayyad capital, the Ayyubid and Mamluk city, the Ottoman city of the pilgrims, the French years and the fire of 1925, and the city that spread over the orchards.

- **What is known:** 113 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap, and 208 lesser mosques have the place and size they have today. The walls of the temple's inner court are those that still stand around the Umayyad Mosque. Today's house outlines are those of Overture Maps, of which about three in five were drawn by Microsoft's programs, and the streets, the Barada and the open canals are OpenStreetMap's.
- **What is estimated:** the canals that are covered today are drawn by hand, and run open until 1930; their widths are guesses. Nobody mapped the orchards, so they are laid out by chance on plots inside the watered land, thickest near the city, and each tree ends when one of today's houses comes within 30 metres. The trees stand further apart than in a real orchard and are drawn larger, so that there are fewer to draw. The Aramaean and Hellenistic towns, the shrine of Hadad and its court, the line of the Roman wall and the outer court of the temple are drawn from descriptions and the plan of 1921. Every house from before our time is made up, as many in each quarter and century as it is thought to have had. Towards the edge of the old town more and more of its lots are gardens, fewer along the main roads, and houses stand in broken rows along the roads out of the gates; which lots were gardens is a guess. The 40 villages of the Ghouta stand where today's districts keep their names, and their size and shape are guesses. Hariqa burns in 1925 and the Christian quarter in 1860, and today's houses there take years after the fire. In the old quarters, Microsoft's outlines that cover a whole block are left out, and the houses there are laid out by rule. Today's houses spread outward between hand-drawn outlines of the city in 1900, 1935 and 1960, and most take their height and year from satellites. The damage of the war after 2011 is not drawn. The ground is today's.
- **Speed** on a Linux machine with a desktop graphics card while the map turns over the old city: 60 frames a second, 2.3 to 2.6 ms a frame at a phone's size with 5.8 to 5.9 million triangles, and 3.1 ms on a large sharp screen with 7.0 to 7.2 million. Most of them are the trees of the orchards. It has not been measured on an M1 or a real phone.
- **Size:** 13 MB on disk for all dates. Deriving takes about 3 minutes.

## The city of Seoul (2026-12-17)

One of the great capitals, from the village of Amsa about 4000 BCE to today in 29 stages, through the Baekje walls of Pungnap and Mongchon, Silla on the Han, the Goryeo town of Namgyeong, Hanyang of the Joseon with its walls and palaces, the Imjin War and the rebuilding, the Korean Empire, the colonial city, the Korean War and the growth south of the Han.

- **What is known:** 115 landmarks are placed and sized by published figures, 82 of them on their outlines in OpenStreetMap, among them the palaces, Jongmyo, the gates and the Government-General building. The walls of Hanyang follow OpenStreetMap where they stand, about 12 km of mapped pieces with or without a name, and the 6 km between them are drawn by hand. Today's house outlines are those of Overture Maps, about half of them drawn from satellite pictures by Shi and others, and the streets and water are OpenStreetMap's.
- **What is estimated:** every house before ours is made up, as many in each quarter and century as it is thought to have had, with a guessed share under tiles: in the walled towns of Baekje, in Namgyeong, whose place is known only roughly, and in the quarters of Hanyang and the towns outside its gates. The palaces are courts of halls of a guessed size between their own landmarks. The pieces of wall that were torn down end in the year of the nearest place on a list of losses from 1907 to 1960. The Han's banks, islands and sandbanks before the works of 1967 to 1986, the Songpa River, Jamsil joined to the north bank before 1925, Bamseom before 1968 and the Saetgang are drawn by hand from general knowledge of old maps and can be off by a few hundred metres. The years of today's buildings come from hand-drawn outlines of the growing city for 1910, 1945, 1970, 1988 and 2005, from GHS-BUILT-S, and from the rule that towers and blocks of flats are not older than the 1970s.
- **Left out:** the building register and the national elevation model of Korea, which need an account, and whose terms for publishing what is derived from them are not clear. The ground is Copernicus's model of 30 m, a model of roofs and treetops, and shows the land won from the river and the hills of rubbish on Nanjido before they were made.
- **Speed** on a Linux machine with a desktop graphics card while the map turns over the old city: 60 frames a second at a phone's size and on a large sharp screen, with 1.8 to 2.3 milliseconds of drawing a frame and 3.6 to 5.1 million triangles. It has not been measured on an M1 or a real phone.
- **Size:** 18 MB on disk for all dates. Deriving takes about 3 minutes.
## The city of Lisbon (2026-12-17)

One of the great capitals, from the hill over the Tagus in 1000 BCE to today in 31 stages, through Roman Olisipo, Moorish al-Ushbuna, the city of the voyages, the earthquake of 1755 and Pombal's Baixa, the land won from the river, and the Expo of 1998.

- **What is known:** 101 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap, and 261 lesser churches have the place and size they have today. Today's buildings are OpenStreetMap's north of the river and in the middle of Almada. Overture adds Microsoft's outlines where OpenStreetMap lacks them, most of all in Seixal, Barreiro and Loures. The arches of the aqueduct follow OpenStreetMap.
- **What is estimated:** no building has a year, so today's take one by rule: the Baixa's from the rebuilding of 1758 to 1805, most of the old quarters' from the 17th to the 19th century, and the rest from hand-drawn outlines of the town for 9 dates and from satellites. The houses before them on their lots, the Roman and Moorish town, the Baixa before 1755, 20 villages and the quarters cleared below the castle and at Martim Moniz are laid out by rule. The bay of the Baixa, the shores and the 16 pieces of land won from the river with their years are drawn by hand from general knowledge of the old plans and can be wrong by a hundred metres or more. The Moorish wall's course is known only in part. In 1520 the Tower of Belém stands about 230 m out from the shore, between the 250 m that the Trienal de Lisboa gives and the 180 to 200 m of other accounts. The ground is today's, so the Baixa does not show that it lay a few metres lower before 1755. After the earthquake the Baixa stands empty until its new houses rise, without ruins.
- **Left out:** the City of Lisbon's CC0 footprints, which have 14% more outlines than OpenStreetMap but no years or heights, its georeferenced historic plans (free to use, but only as tiles to fetch one by one), the census periods of INE per subsection, and DGT's LiDAR, which needs an account.
- **Known flaws:** the Moorish town and the Baixa before 1755 are laid out on lots of one size, so from close by they are more regular than real lanes. The quays are one plain stone wall wherever land won since the 1860s meets the water, and the viaducts of the Vasco da Gama Bridge have arches where the real ones stand on piers.
- **Speed** on a Linux desktop with a graphics card while the map turns: 60 frames a second at a phone's size (1.4 to 5.3 ms, 1.3 to 2 million triangles) and on a large sharp screen (1.7 to 2.1 ms, 1.7 to 2.4 million). It has not been measured on an M1 or a real phone.
- **Size:** 14 MB on disk for all dates. Deriving takes about 5 minutes.

## The city of St Petersburg (2026-12-17)

A capital of Mats's choice after the ten, from the Neva delta in 1000 CE to today in 30 stages: Landskrona, the Swedish fort of Nyenschantz and the town of Nyen, Peter's fortress and Admiralty, the three avenues, the palaces of the 18th century, the floods, the industrial city, the siege, the Soviet blocks and the land won from the Gulf.

- **What is known:** 113 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap, among them the Winter Palace in its three colours, Saint Isaac's, the Kazan Cathedral, Smolny and the Peter and Paul Cathedral with its spire. About 150 lesser churches have their place and size from the map. Today's streets, water and 63,000 house outlines are OpenStreetMap's, and many houses have their floors there.
- **What is estimated:** every house that is gone. Log houses, and plastered brick ones where and when brick was required, stand along today's streets from the year the town reached a place, which is drawn by hand for eight dates. The fires of 1737 and 1862, the flood of 1824 and the firewood of the siege end some of them. Nyen and the villages are laid out by rule where later maps and names put them, and so are the timber houses in the yards of Nyenschantz and of the Peter and Paul Fortress before 1765. The forts' ramparts follow the traces of the map and of Swedish plans, and the year each bastion of Peter and Paul was rebuilt in brick is published for some and guessed for the rest. The land won from the Gulf, the canals that were dug and filled, the moats and the ditches are drawn by hand, the moats wider than they may have been so that they show from above. Only 3,000 of today's houses have a year in the map, so the rest take one from rules and satellites. The city's register of house years could not be reached and is not used.
- **Speed** on this Linux machine's graphics card while the map turns over the middle: 60 frames a second at a phone's size (2.5 to 2.6 ms a frame, 3.5 to 5.3 million triangles) and on a large sharp screen (2.8 to 3.7 ms, 3.8 to 6 million). The town of 1850 to 1910 has the most triangles. It has not been measured on an M1 or a real phone.
- **Size:** 19 MB on disk for all dates. Deriving takes about 10 minutes.
## The city of Samarkand (2026-12-17)

One of the great capitals, on the Zarafshan's oasis. It runs from 699 BCE to today in 30 stages, from Marakanda on the plateau of Afrasiab through Alexander, the Sogdian kings, the Arab conquest, the Samanids and the Karakhanids, the Mongols in 1220, Timur's capital with Bibi-Khanym, Gur-e Amir and Shah-i-Zinda, Ulugh Beg's Registan and observatory, the Shaybanids, the empty years of the 1720s, the emirs of Bukhara, the Russian town and the railway, the Soviet city and Silk Road Samarkand.

- **What is known:** 111 landmarks are placed from OpenStreetMap and sized by published figures where they exist, and the lesser mosques have the place and size they have today. Afrasiab is OpenStreetMap's outline of the site. Today's house outlines are those of Overture Maps, about half of them drawn by Microsoft's programs, and the streets, the Zarafshan, the Siab, the Dargom and the canals are OpenStreetMap's.
- **What is estimated:** the walls of Afrasiab follow the plateau's edge on broad banks of earth, and after 1220 they are worn ramparts of loess on a bare plateau with patches of grass and scrub. The places of the four gates of Afrasiab and the six of Timur's wall are estimates. The suburbs below it, the line of Timur's wall, the citadel with Kok Saray, the Russian town and Timur's gardens are drawn by hand from descriptions and today's streets, and the gardens' places are known only roughly. Every house from before our time is made up, as many in each quarter and century as it is thought to have had. In the old city they stand wall to wall around courts in blocks between today's lanes, whole patches filling or emptying together, with gardens on more of the lots away from the bazaars. Buildings of today with four floors or more, or larger than 1,200 square metres, come after the low town of mud brick unless OpenStreetMap gives a year. The villages of the oasis stand where places of the same name are today, with guessed sizes, as houses along a few winding lanes, each with a walled garden. Each quarter of the old city has a pool with trees, placed by rule, and Kok Saray lies half in ruins in the 18th century. Nobody mapped the orchards, so they are laid out by chance on plots inside the watered land, larger and further apart than real ones. The canals are today's at all dates. Many lesser mosques, madrasas and shrines have estimated years, and the tombs of Shah-i-Zinda without an outline in OpenStreetMap are placed from a survey listed in Wikidata. The ground is today's.
- **Speed** on this Linux machine's graphics card while the map turns over the old city: 60 frames a second at a phone's size (2.5 to 3.2 ms a frame, 5.4 to 5.9 million triangles, most of them trees) and on a large sharp screen (3.5 ms, 6.6 million).
- **Size:** 13 MB on disk for all dates. Deriving takes about 3 minutes.

## The city of Fez (2026-12-17)

One of the great capitals, in the valley of the Wadi Fes, from 750 to today in 28 stages, through Madinat Fas of Idris I and al-Aliya of Idris II, the refugees from Córdoba and Kairouan, the Qarawiyyin, the Almoravids who joined the two banks, the Almohad walls, the Marinid capital with Fes el-Jdid, its schools and its Mellah, the Saadian forts, the Alaouites, the protectorate with its ville nouvelle, and the city that spread over the hills.

- **What is known:** 72 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap, among them the Qarawiyyin, the shrine of Moulay Idris II, the madrasas, the tanneries, the gates and the forts. 119 lesser mosques have the place and size they have today. The walls follow OpenStreetMap where they stand. Outside the walls of the medina, today's 59,000 house outlines are those of Overture Maps, and the streets and the Wadi Fes are OpenStreetMap's.
- **What is estimated:** every house before ours is made up, as many in each quarter and century as it is thought to have had, wall to wall in blocks between today's lanes, with whole patches filling or emptying together. Inside the walls of the medina, today's houses are made up the same way, because the outlines of today there are blobs a few metres apart. The large outlines of the ville nouvelle are cut into the wings of blocks of flats around a court. The graves of the cemeteries are laid out by rule. The walls of Madinat Fas and al-Aliya before 1070, and the line of the Almoravid wall, are drawn by hand from descriptions. The Wadi Fes runs open under today's covered stretches until 1950, and its width and the two canals inside the walls are sketches. The gardens of the valley, the Mosara garden of the Marinids, the olive groves and the fruit trees in the garden lots of the medina are laid out by chance where gardens are known to have been. The halls and courts of Dar al-Makhzen are guessed, because the palace is closed and its outline on the map is one block. The population of about 200,000 in 1150 is an estimate. Today's houses spread outward between hand-drawn outlines of the city in 1912, 1935 and 1960, with ragged edges, and most take their year from satellites. The ground is today's.
- **Speed** on a Linux machine with a desktop graphics card while the map turns over the old city: 60 frames a second, 2.2 to 2.4 ms a frame at a phone's size with 3.0 to 5.1 million triangles, and 3.1 ms on a large sharp screen with 5.3 million. It has not been measured on an M1 or a real phone.
- **Size:** 8.1 MB on disk for all dates. Deriving takes about 2 minutes.

## Sea-level records that may be published (2026-12-17)

The owner asked that the atlas publish only what open licences allow. The sea-level records in the inspector now come from two sources, each its own file with its own credit and terms.

- **GAPSLIP V2.1** is recorded as CC BY-SA 4.0, the stricter of its two statements, and its layer is published under CC BY-SA 4.0 with Gowan's citations, the DOI and a note of the changes (in the GeoJSON itself and `NOTICE.md`).
- **Left out:** 1,050 GAPSLIP rows that came from data sets deposited under CC BY-NC 3.0. These are all 605 rows of the Russian Arctic (Baranskaya et al. 2018) and the 445 rows of Southeast Asia from SEAMIS (Mann et al. 2019). The 166 rows of Southeast Asia from other studies stay, among them Huon Peninsula and the Sunda Shelf. Of the rows the reconstructions reach (27,500 years), 8,049 remain of 9,082. The letter to Gowan asks whether the two may be passed on. `NON_COMMERCIAL` in `importers/gapslip.py` lists them.
- **Added:** Hibbert et al. 2018 (CC BY 4.0), about 2,600 dated corals, mangroves and other markers, nearly all far from the ice sheets: the Caribbean, the Indian Ocean, the Pacific, Australia, China and Southeast Asia. Markers the authors rejected are left out, and so are 458 that GAPSLIP already holds, found by lab code or by place, age and height. 1,276 remain within 27,500 years. Singapore, Malaysia, Thailand and Vietnam have records again this way.
- **Residuals** compare both sets with ICE-7G_NA and PaleoMIST 1.0 (`model_series` and `MODEL_SOURCES` in `derivations/gapslip.py`). Both models are open, so both sets may be published.
- **Next, not in this step:** the regional HOLSEA sets, all CC BY 4.0, most needing radiocarbon calibration first: the Baltic (doi:10.5880/gfz.1.3.2020.003, partly in GAPSLIP already), the Netherlands (HOLSEA-NL, Zenodo 18175583), Atlantic Europe (Zenodo 17193097), eastern Canada (doi:10.17632/fx4hcmf4bv, in GAPSLIP already), Chile (doi:10.17632/9459bd6gpt) and the Caribbean (Zenodo 14807856).

## The city of Amsterdam (2026-12-17)

The city of canals on the IJ, from the peat bog and the dam in the Amstel around 1270 to today in 29 stages: the burgwallen, the fires of 1421 and 1452, the Golden Age and its ring of canals, the islands of the port, the Haarlemmermeer drained, the station on its islands, the Plan Zuid, the war, the Bijlmer, IJburg and the city of today.

- **What is known:** 129 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap. Today's 153,000 buildings have their outlines from OpenStreetMap, their year of construction from the national register of buildings (BAG), and their height and kind of roof as the 3D BAG measured them from the air. Today's canals, harbours and ditches are OpenStreetMap's, and the ground is AHN5, the national height model at 5 m.
- **What is estimated:** every house before today's stands on the outline of one of today's, cut into lots where a later building took several, from the year the town reached the place, which is drawn by hand for 12 dates. The houses are of wood until the 15th century and of brick after, and the fires of 1421 and 1452 end them. Vlooienburg and the Jodenbuurt by the Mr. Visserplein, which were cleared, are laid out by rule, and so are the farms along the dikes and the villages. The register's years of old houses are often round, and those it does not know take the years of their neighbours. The canals that were filled, the shores of the IJ and of the lakes before they were drained, and the land won from the water are drawn by hand for 30 ages; they can be off by fifty to a few hundred metres. The years of the harbours west of the Houthaven are rough, taken by area from east to west. A bridge of today stands from the age in which its canal was dug and both its ends were on land, and none in the polders before 1850. The ditches that cut the polders into strips are today's at every date after the land was drained. The shores of the lakes before they were drained are drawn as a few points with a smooth, wavy edge, so their line is a guess. The gardens behind the old houses are grass and fruit trees, as many as guessed, until the 17th to 19th centuries built them over, and the Dam is small until the houses west of it were cleared for the new town hall.
- **Left out:** HisGIS and the old maps of the city archive (maps.amsterdam.nl), whose terms for reuse are not clear enough, and the Historische Bodeminformatie dataset, which has no licence. The Noord-Holland extract of OpenStreetMap misses 3.4% of the ground, so the whole Netherlands extract is read. The ramparts of 1613 and 1660 are drawn as banks without their bastions, and the widening of the Amsterdam-Rijnkanaal is not drawn.
- **Known flaws:** the ground is today's, so the old town is several metres higher than it was in the 13th century, and the peat around it has sunk since. From 30 km up the edge of the city's ground shows, where the IJ of 1300 meets the atlas's map of today.
- **Speed** on a Linux machine with a desktop graphics card while the map turns over the Dam: 60 frames a second, 1.9 ms a frame at a phone's size with 3.1 to 3.3 million triangles, and 2.1 to 2.4 ms on a large sharp screen with 3.8 to 3.9 million. It has not been measured on an M1 or a real phone.
- **Size:** 24 MB on disk for all dates, more than the 20 MB aimed at, since Amsterdam has 249,000 houses through time. Deriving takes about 10 minutes.

## The city of Stockholm (2026-12-17)

A capital of Mats's choice, from an archipelago in 1000 BCE to today in 31 stages: the land rising out of the sea, the farms of the Iron Age, the outlet of Mälaren, the town of Birger Jarl, the Stockholm Bloodbath, the great power years, the burning of Tre Kronor and the new palace, the stone city of the 1880s, the clearing of Klara and the suburbs of the Tunnelbana.

- **What is known:** 94 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap, among them the Royal Palace, Storkyrkan, Riddarholmskyrkan, the City Hall with its tower and the Hötorget towers. Today's streets, water and 201,775 house outlines are OpenStreetMap's; 33,431 houses have their floors there and 3,557 a year. The shore displacement of the Stockholm area, about 14 metres since 1000 BCE and 3 metres since 1300, is published by geologists.
- **What is estimated:** every house that is gone. Timber houses, bare until the 17th century and then painted red or ochre, and brick ones where and when brick was usual or required, stand in rows along today's streets, with yards, gardens and trees behind them and more or fewer houses from street to street, from the year the town reached a place. That is drawn by hand for eight dates, and its straight lines are moved at random by about 70 m so that the town's edge is ragged. The fires of 1407, 1625, 1723 and 1759 end some of them. The farms and villages are laid out by rule where later names put them, in groups of a few houses. The water of each age is today's bare ground under the risen sea, from a model of roofs and treetops, so an old shore can be off by a hundred metres in the built-up city. The quays and fills, the canals dug later and the lakes filled in, such as Fatburen, are drawn by hand. The years of today's houses without one in the map come from rules and from GHS-BUILT-S.
- **Left out:** Lantmäteriet's elevation model, which needs an account. The ground is Copernicus's model of 30 m.
- **Speed** on this Linux machine's graphics card while the map turns over the middle: 60 frames a second at a phone's size (2 to 2.9 ms a frame, 3.9 to 5.2 million triangles) and on a large sharp screen (2.3 ms, 5.7 million in 1900). It has not been measured on an M1 or a real phone.
- **Size:** 21 MB on disk for all dates. Deriving takes about 4 minutes.

## The city of Hanoi (2026-12-17)

A capital of Mats's choice, on the right bank of the Red River, from the ramparts of Cổ Loa in 300 BCE to today in 31 stages: Âu Lạc, the Han and Tang towns of Tống Bình and Đại La, Thăng Long of the Lý, the Mongols, the Ming, the Lê and the Trịnh lords, the Tây Sơn, the Nguyễn citadel, the French city and the Long Biên Bridge, the wars, the bombing of 1972 and the city that spread over the rice fields.

- **What is known:** 100 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap, among them the Flag Tower, Đoan Môn, Kính Thiên's dragon steps, the Temple of Literature, the One Pillar Pagoda, the Opera and the mausoleum. The dikes follow the streets on their tops, and today's lakes and streets are OpenStreetMap's. Today's house outlines are Overture's, of which 533,272 were drawn by Google's programs, 203,103 by Microsoft's and 174,604 are OpenStreetMap's.
- **What is estimated:** the walls of Đại La and of the imperial city before 1805 are rectangles of the sizes the sources give, around the hall of Kính Thiên. Cổ Loa's ramparts follow rises in today's ground, and the palace there stands by the temple, as tradition has it. The river's bank before 1900, its sandbanks and the heights of the dikes in each age are guesses, as are the ponds the city filled, which are placed by rule in low ground it built over. Every house from before our time is made up: the walled seat of the Tang governors with its halls, barracks and market, the town inside Đại La's walls, tube houses on narrow lots cut along today's streets of the old quarter, halls around yards and trees in the imperial city, and 140 villages at the places that keep their names, each with a pond, a communal house and a hedge of bamboo, in sizes and shapes that are guesses. The lakes that are gone have shores drawn by hand, waved and rounded by rule. The Long Biên Bridge is a flat deck without its steel truss. Some village temples have no known date and stand from estimated years between 1600 and 1800. Today's houses take their height and year from satellites and from hand-drawn outlines of the city in four ages. The rice fields are small flooded beds in the shader, each a little ahead of or behind its neighbours. The ground is today's.
- **Speed** on this Linux machine's graphics card while the map turns over the middle: 60 frames a second at a phone's size (1.7 to 2.2 ms a frame, 2.0 to 3.3 million triangles) and on a large screen (2.2 to 2.5 ms, 3.2 to 3.4 million). The town of 1500 has the most triangles. It has not been measured on an M1 or a real phone.
- **Size:** 15 MB on disk for all dates. Deriving takes about 5 minutes.
## The city of Bangkok (2026-12-17)

A capital of Mats's choice after the ten, from the villages in the loop of the Chao Phraya in 1350 to today in 29 stages: the customs post of Bang Kok, the shortcut of 1542, the forts of the 1680s and the siege of 1688, Taksin's Thonburi, Rattanakosin with its palace, temples, walls and moats, the Chinese town of Sampheng, the city on the water, the roads and Dusit of the 19th century, the bridges, the war, the filled canals, the growth since the 1960s and the towers.

- **What is known:** 77 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap, among them Wat Arun, the Grand Palace with Wat Phra Kaew and its throne halls, Wat Pho with its four great stupas, the Golden Mount, Phra Sumen and Mahakan forts and the towers of today. The halls of 24 temples and palaces take the years of their precincts, and other temples' halls a year by rule. The river, the moats and the canals are OpenStreetMap's, with the years they were dug from their articles. Today's house outlines are those of Overture Maps, two thirds of them drawn from satellite pictures by Google.
- **What is estimated:** every house before ours: rows of houses on posts along the river and the canals, houses on rafts on the river from the 1780s to the 1950s, the quarters of the towns, the palaces and Sampheng, villages along the nearest canal at places that keep their names, and farms along the canals until satellites see their ground built over. How many there were in each year is a guess. The river's old loop is today's canals made wider until 1542 and 1700, and the reach of today's river in front of the Grand Palace is drawn as land until the shortcut. The walls of Bang Kok and Thonburi, the forts of Rama I that are gone, the canals along Rama IV and Silom roads, and the orchards of Thonburi, Bang Kho Laem and Samsen are drawn by hand. Canals east of the river without a known year appear in 1800, 1825, 1850 or 1875 by chance. The city that grew from 1906 to 1958 is laid out by rule inside rough outlines of the built city in 1936 and 1958, later the farther from the outline before: rows of shophouses along today's main roads and canals, and wooden houses on posts in gardens behind them, only along the lanes farther out. Today's houses replace them as satellites saw them built, and today's large buildings stand from when the city reached them. Only 1,155 of today's 1.28 million outlines have a height, so the rest take the mean height of their hectare from GHS-BUILT-H.
- **Left out:** the ground before the city sank by up to a metre since the 1970s, and the Memorial Bridge's gap from 1945 to 1949. The ground is Copernicus's model of 30 m, a model of roofs and treetops.
- **Speed** on this Linux machine's graphics card while the map turns over the middle: 60 frames a second at a phone's size (2.7 to 4 ms a frame, 4.1 to 5.9 million triangles) and on a large sharp screen (2.9 to 3.1 ms, 5.2 to 7.2 million). The city of 1950, with today's city and the houses that grew before it, has the most triangles, and 1850, with its houses on posts and rafts, the next most. It has not been measured on an M1 or a real phone.
- **Size:** 29 MB on disk for all dates. Deriving takes about 5 minutes 20 seconds.

## The city of Nara (2026-12-17)

A capital of Mats's choice after the ten, from the Saki tombs in 400 to today in 32 stages: the keyhole tombs, Ikaruga and Hōryū-ji, the plan of Heijō-kyō with its palace, temples and wards, Kuni-kyō, the Great Buddha, the town of the temples after 784, the burnings of 1180 and 1567, Nara-machi and Kōriyama in the Edo period, Nara Park, and the palace site dug since 1959.

- **What is known:** 92 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap, among them the Daibutsuden in its three halls, the pagodas of Kōfuku-ji, Yakushi-ji and Hōryū-ji, and the rebuilt Daigokuden and Suzakumon. The plan of Heijō-kyō has its avenues 532.5 m apart, as published, placed on the rebuilt Suzakumon and turned as the axis runs to the rebuilt Daigokuden; it puts the Rajōmon within about 30 m of its dug-up place. Today's buildings are OpenStreetMap's, 716,807 in the box, with the mean height of their hectare from satellites. The lengths and heights of eleven tombs are published, and the axes of seven come from the model of roofs.
- **What is estimated:** every house before our time. In Heijō-kyō nobles' mansions fill whole blocks and commoners' houses line the streets, ward by ward as full as guessed, and they empty after 784 but for the outer capital. The towns of the temples, Nara-machi, Kitamachi and Kōriyama lie between today's lanes; each age is laid out apart. The Edo towns end in a ragged fringe by rule, keep the grounds of their temples and the deep insides of their blocks as gardens, and thin out after 1700 as Nara lost a third of its people by 1857; which lots fell empty is a guess. Trees stand in the yards of old houses by rule. Kuni-kyō's town is a guess south of its hall. 45 villages lie where place names keep old names. Ponds inside the plan come in 900, and small ponds outside it in 1300, as when each was dug is not known. The woods of the hills are today's at every date, but those of the town, Nara Park and the precincts grow in 1890, thinning into the old woods at their edge. The fields lie in squares of strips on the plan's lines everywhere, though the basin's own squares of 109 m ran on lines of their own. The rivers keep today's beds.
- **Left out:** PLATEAU, which has no files for Nara, and the 5 m elevation model of the Geospatial Information Authority, which needs leave to publish.
- **Known flaws:** the palace courts and the markets are packed earth, large bare squares from close by. Kōriyama castle has its moats and keep but no stone walls. The streets of Heijō-kyō draw a tan grid from 10 km up.
- **Speed** on this Linux machine's graphics card while the map turns over the middle: 60 frames a second at a phone's size (1.6 to 2.1 ms a frame, 2.9 to 3.3 million triangles) and on a large sharp screen (2.3 to 2.4 ms, 3.8 to 4 million). It has not been measured on an M1 or a real phone.
- **Size:** 14 MB on disk for all dates. Deriving takes about 2 minutes.

## The city of Berlin (2026-12-17)

One of the great capitals, from a Bronze Age village at Lichterfelde in 1000 BCE to today in 31 stages, through the Slavic castles of Spandau and Köpenick, the twin towns of Berlin and Cölln, the fortress of the Great Elector, the royal capital, the tenements of the empire, the Nazi years and the bombing, the divided city with its Wall, and the capital again.

- **What is known:** 139 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap. The State of Berlin publishes much of the city's past as open data, and the city draws on it: the measured heights and roofs of today's buildings, the number of houses of each block built in each decade, the Wall and its strip as they were in 1989, and maps of the historic middle for eight dates from 1650 to 1940, with the damage of 1945. The derivation reads the maps by their colours: built blocks, water, the town wall and the fortress. The ground is the state's model at 1 m.
- **What is estimated:** the year of each of today's houses within the decade its block counts, and before 1901 within a span of about 25 years that grows later with the distance from the middle. Every house that is gone is made up: rows along the blocks of the maps from the first map that shows them, the buildings of 1945 on the outlines of the damage map, tenements around courts where today's houses are younger than 1945, and farms along the streets of 43 villages. Which tenements outside the middle the bombs ended, and in which of the years 1943 to 1945, is a guess from what replaced them, and the ruins stand for a guessed number of years. Inside the Ringbahn, tenements also stand on the blocks of later estates, schools and offices, and on land of up to 10 ha that has no house in 1940 but built blocks around it, such as the parks laid out on bombed blocks. Parks larger than 5 ha and squares whose names end in "platz" count as parks of before the war and stay open. The town of 1250 to 1600 has gardens and fruit trees behind its rows, and its wall has a half tower every 45 m, which is a guess. The early settlements, Spandau and Köpenick before the maps are laid out by rule. The window of the maps is 3.3 by 3.1 km; outside it the water is today's without the canals before they were dug. The embankments and cuttings of railways and motorways are filled in from the ground beside them; the rubble hills of the 1950s, such as the Teufelsberg, stand at all dates.
- **Speed** on this Linux machine's graphics card while the map turns over the middle: 60 frames a second at a phone's size (2.8 million triangles today, 4.2 million in 1900) and on a large sharp screen (3.6 and 5.1 million), with 1.8 to 5.3 ms a frame once the tiles are loaded. It has not been measured on an M1 or a real phone.
- **Size:** 22 MB on disk for all dates. Deriving takes about 6 minutes.

## The city of Madrid (2026-12-17)

The capital of Spain, from the Roman farms by the Manzanares in 100 to today in 29 stages, through the fortress of Mayrit, the Christian town, the court of the Habsburgs from 1561, the Royal Palace after the Alcázar burned in 1734, the Ensanche, the Gran Vía, the siege of 1936 to 1939 and the towers of the Castellana.

- **What is known:** 113 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap. Inside the seven municipalities around the middle, today's buildings are the Spanish cadastre's, with the year it gives each and the floors of each part, so a building's height follows its highest third and its low wings are drawn apart. The ground is IGN's MDT05 at 5 metres.
- **What is estimated:** the cadastre gives many old houses a round year, such as 1900; those take a year between the time the city reached their place and that year. The cadastre's year can also be that of a thorough renovation. Every house before today's is made up: in the old town on lots between today's streets, as full as each quarter is thought to have been, and outside it one house before each of today's that came long after the city reached its place. Houses in the front line of 1936 to 1939 end in broken walls and rubble until today's house replaces them; the front is known to a few hundred metres, and how far the damage reached is a guess. The walls of Mayrit and the Christian wall are drawn through their remains and gates and can be wrong by tens of metres. The streams, the Manzanares's braided channels and sand bars before its walls of 1914 to 1925, the villages' sizes and the Roman farms are guesses, and the Roman villa's plan is a plain court. The suburbs of each age fill from the older town outwards and along the roads, in patches about 150 m across, and the gardens and orchards between the houses before 1890 are placed by chance, more of them away from the middle. Beyond the cadastre's municipalities, buildings are OpenStreetMap's with years from satellites.
- **Known flaws:** the wall of 1625 is pale and 4.5 m high, so from 3 to 6 km it still shows as a faint line where only fields lie beside it, east and south of the town. Elsewhere the town reaches the wall, so its edge is sharp there, as the wall made it.
- **Speed** on a Linux computer with a graphics card while the map turns over the middle: 60 frames a second at a phone's size (1.8 to 2.4 ms, 3.3 million triangles in 1700, 5.0 million in 1939 and 4.4 million today) and on a large sharp screen (3.0 ms, 5.8 million today). It has not been measured on an M1 or a real phone.
- **Size:** 22 MB on disk for all dates, a little more than the 20 MB aimed at. Deriving takes about 7 minutes, and reading the cadastre the first time takes a few more.

## The city of Prague (2026-12-17)

The capital of Bohemia on the Vltava, from the Slavs' hamlets of the 6th century to today in 31 stages: the hillforts of Šárka and Levý Hradec, the castle of the Přemyslids, the Judith Bridge, the towns of the 13th century, the New Town of Charles IV, the Hussite wars, Rudolf's court, the Baroque city, Karlín and the railway, the clearing of the Jewish Town, the capital of Czechoslovakia, the occupation, the housing estates and today.

- **What is known:** 95 landmarks stand on their outlines in OpenStreetMap or are placed from published plans, and are sized by published figures where they exist. IPR Praha's open data give the floors and roofs of today's buildings and the oldest map that shows each of them, the land built on from 1840 to 2010, and the old roads. The ground is ČÚZK's DMR 5G. The walls follow today's streets and OpenStreetMap's pieces of them, the bastions of the left bank are OpenStreetMap's, and the old loop of the river at Libeň, the arm of Karlín and the harbours follow the old maps in IPR Praha's archive.
- **What is estimated:** the year of a building of today within the period of the map that first shows it. The houses of the stable cadastre of 1842 stand from the year their town is thought to have reached their place, with medieval houses before them. The rest of the land of 1840 is laid out by rule, as full as each town is thought to have been in each year, with the fires of 1420 and 1541 on the left bank and of 1689 in the Jewish Town. Gardens, orchards and courtyards fill much of the ground between the houses before the 19th century, fewest around the Old Town Square, and more after the fires. Houses of 1843 to 1918 that are gone are drawn where a later house stands among older ones, or on land that the maps of 1880 and 1920 show built on. The hamlets and hillforts before the castle and the villages outside the city are round patches by rule. The banks of the river before the embankments are drawn by hand from the maps of 1816 and 1891.
- **Known flaws:** the Baroque ramparts follow the line of the walls without the points of their bastions, except where OpenStreetMap has the pieces that stand. The ground is today's.
- **Speed** on a Linux computer with a graphics card while the map turns over the Old Town: 60 frames a second at a phone's size, with 2.1 ms a frame and 3.4 million triangles in 1750 and 1.8 ms and 2.4 million today, and on a large sharp screen today (2.6 ms, 3.1 million). It has not been measured on an M1 or a real phone.
- **Size:** 17 MB on disk for all dates. Deriving takes about 6 minutes, with today's houses made in a forked process.

## The city of Gyeongju (2026-12-19)

The capital of Silla, from the six villages of Saro in 100 BCE to today in 30 stages: Wolseong, the great tombs, Hwangnyongsa and its pagoda of nine storeys, Bunhwangsa and Cheomseongdae, the city of blocks, Donggung and its pond, Bulguksa and Seokguram, the fall of Silla, the walled town of the Goryeo and the Joseon, the railway, the gold crowns, the tomb park, Bomun and the high-speed line.

- **What is known:** 113 landmarks are placed and sized by published figures, many of them on their outlines in OpenStreetMap: 41 tombs as round mounds of their published sizes, the stone pagodas, Cheomseongdae with its 27 courses, the halls of Bulguksa, Woljeonggyo with its gate towers, the gates of the walled town and the halls of Hwangnyongsa on their dug foundations. The start years of 61 landmarks are in the articles they cite. The Silla plan has the block of 167.5 by 172.5 m between the middle lines of the streets that the dig of block S1E1 found, with streets of 7 m and avenues of 16 m, turned 3 degrees west of north as the temples are, and placed on the four blocks of Hwangnyongsa. Today's buildings are Overture's, 23,880 from Shi and others and 6,672 from OpenStreetMap, with years from hand-drawn outlines of the town before 1980 and from satellites after it. The Joseon counts of people and today's census are in `population.yaml`.
- **What is estimated:** every house before our time. How far the plan reached and when each ward was laid out are guesses: the middle wards grow from 553, the outer ones from about 680, all are fullest in 880, and they empty by 1100 but for the villages and the walled town. The houses in the blocks are placed by Seoul's rules, under tiles or straw, with the share of tiles growing until 880, when the Samguk yusa says no house in the capital was thatched. The palace halls of Wolseong and Donggung are plain halls of guessed sizes. Many landmarks have no published size, and their `built` notes say so, and the dates of tombs whose owner is unknown are the century of their type. The Joseon town and its suburbs fill between today's lanes. The houses cleared around the tombs in the 1970s end then, and their land turns to lawn.
- **Left out:** the plans of the dug blocks and palaces, which are printed in reports without an open licence.
- **Known flaws:** the halls of Wolseong and Donggung are grey boxes from close by. Seoak Seowon's founding is 1561 to 1563 by the Heritage Service but 1651 in the English article it cites.
- **Speed** on a Linux computer with a graphics card while the map turns over the middle: 60 frames a second at a phone's size (1.8 ms and 3.6 million triangles in 750, 2.0 ms and 3.1 million today) and on a large sharp screen (2.8 ms and 5.8 million in 750, 2.9 ms and 5.3 million today). It has not been measured on an M1 or a real phone.
- **Size:** 12 MB on disk for all dates. Deriving takes about 2 minutes.

## The city of Venice (2026-12-19)

One of the great capitals, from Roman Altinum on the shore of the lagoon in 100 BCE to today in 30 stages: the flight into the lagoon, Torcello, the doges at Malamocco and then at the Rialto, the body of Saint Mark, the fire of 976, the new San Marco, the Arsenale, the Peace of Venice, the plunder of Constantinople, Murano's glass, the Black Death, the Gothic palaces, the Ghetto, Sansovino's piazza, the stone Rialto Bridge, the Salute, the end of the Republic, Napoleon's gardens, the railway bridge, the port, the fall of the campanile, Porto Marghera, the flood of 1966 and the city of today.

- **What is known:** 113 landmarks are placed and sized by published figures, most of them on their outlines in OpenStreetMap, among them San Marco with its five domes, the Doge's Palace with its arcades, the campanile and its fall in 1902, the Procuratie, the Salute, Palladio's churches, the Frari, the Arsenale's gate and the cathedral of Torcello. Today's 52,739 buildings, the canals and the salt marshes are OpenStreetMap's, and so are about 360 of today's small bridges. The ground is TINITALY's at 10 m, which has no heights over the water and the marshes. The land made in the lagoon, such as the Fondamente Nove, the station, the Marittima, Sant'Elena, Piazzale Roma, the Tronchetto, Sacca Fisola and the zones of Porto Marghera, takes the years of its works from its articles.
- **What is estimated:** every house before today's. They stand on today's outlines, cut into lots where a later building took several, from the year the town reached the place, which is drawn as uneven patches around the first churches for 700, 900, 1100 and 1300 and the whole city by 1500. Before that the islands of the city are lagoon. The houses are of wood until 1150 to 1450 and of brick after, and the fires of 976 and 1514 end some of them. The years of today's houses in the old city are drawn by chance from a share of each century by part of the city, and on the mainland from satellites since 1975. Altinum, Torcello and Mazzorbo before they emptied, Metamauco, the quarter Napoleon cleared for his gardens in Castello, and twelve villages of the mainland are laid out by rule. Today's small bridges stand from 1400; the Rialto's wooden bridges, the iron bridges of the Accademia and the Scalzi and the railway bridge are drawn by hand. The Arsenale's walls follow points that are guesses.
- **Left out:** the city's own open data at dati.venezia.it, which a bot wall closes to scripts, and the shores of the lagoon before the 20th century: the salt marshes, channels and mud flats are today's at every date.
- **Known flaws:** the ground is today's, and the city has sunk by about a metre since its first centuries. The Ghetto does not stand out from the houses around it.
- **Speed** on a Linux computer with a graphics card while the map turns over the Rialto: 60 frames a second at a phone's size (1.5 to 1.6 ms a frame, 1.7 million triangles in 1400 and 1700, 1.2 ms and 0.7 million today) and on a large sharp screen (2.5 ms, 2.0 million in 1700). It has not been measured on an M1 or a real phone.
- **Size:** 11 MB on disk for all dates. Deriving takes about 3 minutes.

## The city of Budapest (2026-12-19)

The capital of Hungary on both banks of the Danube, from the villages of the Bronze Age in 1000 BCE to today in 31 stages: the Eravisci on Gellért Hill, the fortress of the legion and the two towns of Aquincum, the Magyars, Buda on Castle Hill after the Mongols, the court of Matthias, Ottoman Buda and its baths, the siege of 1686, Baroque Buda and Pest, the flood of 1838, the Chain Bridge, the union of 1873, the millennium, the siege of 1944 and 1945, the revolution of 1956, the housing estates and today.

- **What is known:** 113 landmarks stand on their outlines in OpenStreetMap or at published places, sized by published figures where they exist. The Chain Bridge and the Elisabeth Bridge hang from their towers, and the other bridges are OpenStreetMap's, standing in the years of their own spans, so the bridges blown up in 1944 and 1945 come back years apart. The walls of the legion's fortress and of Buda follow OpenStreetMap. Today's buildings are OpenStreetMap's, about 328,000 of them, with their floors where it gives them. The ground is the Copernicus model of roofs at 30 metres, made bare.
- **What is estimated:** OpenStreetMap gives a year to about 1 building in 100, so the rest take one from their ring of boulevards (the Inner City, the Grand Boulevard and the Hungária ring), their floors and use, or GHSL after 1975. The towns reach each place in seven drawn steps from 1725 to 1940, and houses stand along today's streets from then, with yards behind them. Aquincum, the medieval towns, Ottoman Buda and the villages are laid out by rule with an estimated share of their lots built on in each century. The Danube is 25 to 30 metres wider along both banks before its quays, Margaret Island is three islands until the 1870s, and the Lágymányos lake lasts until 1900. The pontoon bridges, the walls of Pest and of the Water Town, the Ottoman mosque and the Roman headquarters are placed to within tens of metres.
- **Known flaws:** the houses of 1944 and 1945 are not shown in ruins, only the castle. The ground is today's, so Castle Hill keeps its later terraces and the riverbanks their quays' height.
- **Speed** on a Linux computer with a graphics card while the map turns over the middle: 60 frames a second at a phone's size (2.2 ms and 4.1 million triangles in 1900, 2.3 ms and 3.5 million today) and on a large sharp screen today (2.8 ms, 5.4 million). It has not been measured on an M1 or a real phone.
- **Size:** 18 MB on disk for all dates. Deriving takes about 5 minutes on a busy computer, and reading OpenStreetMap the first time takes 3 more.
## The city of Angkor (2026-12-19)

The Khmer capital, from the plain north of the Tonle Sap in 800 to Siem Reap today in 28 stages: Hariharalaya and its baray, Lolei, Yasovarman's Yasodharapura around Phnom Bakheng with the East Baray, Koh Ker, Pre Rup and Ta Keo, Suryavarman I's palace and the West Baray, the Baphuon, Angkor Wat, the Cham sack of 1177, Jayavarman VII's Ta Prohm, Preah Khan and Angkor Thom with the Bayon, Zhou Daguan, the court's move south in 1431, the reliefs of Ang Chan and the pilgrims of the 16th and 17th centuries, Siamese rule, Mouhot, the French conservation, the wars, the World Heritage listing and the closing of the old airport.

- **What is known:** 100 landmarks are placed on their OpenStreetMap outlines and sized by published figures, among them Angkor Wat, the Bayon, the Baphuon, Phnom Bakheng, Pre Rup, Ta Keo, the East Mebon, Ta Prohm, Preah Khan, Banteay Kdei, the gates and terraces of Angkor Thom and the temples of Roluos. They are drawn with a new kind, `khmer` (`web/src/city/angkor.ts`): terraces, galleries with corner and gate towers, lotus-bud towers, some with faces, walls, halls and rows of small towers. The moats, the West Baray, Srah Srang, the Jayatataka, the walls of Angkor Thom, the royal palace, Angkor Wat and four temples of Jayavarman VII are OpenStreetMap's, and their laterite is drawn weathered dark red-brown and grey. Today's houses are Overture's, two fifths of them Google's.
- **What is estimated:** every house before ours. The medieval city is laid out by rule from published descriptions of the lidar, whose data are not open: blocks of 100 m with four mounds and a pond inside Angkor Wat's wall, a grid of about one pond every 60 m inside Angkor Thom and of 80 m in the enclosures of Ta Prohm and Preah Khan, and groups of houses around ponds over the plain, as full in each century as Klassen and others (2021) estimate. The houses are wooden, on posts, under thatch, with a few tiled roofs. After 1431 the zones empty, and the forest grows back over them between 1460 and 1700, except inside Angkor Wat's wall, which stays open until about 1800. Villages after that are one wooden house before each of today's village houses. The dry East Baray and Indratataka are drawn by hand, and when they and the Jayatataka held water is a guess to the century. The upper parts of the Baphuon, the Phimeanakas and the gates that have fallen, and the halls of the palace, are reconstructions. Siem Reap's outlines before 1995 are guesses.
- **The ground:** Copernicus's model of the surface measures the treetops, and the forest of Angkor stands 20 to 40 m high over kilometres. `derivations/angkor/relief.py` takes the plain from the lowest cells within 3 km and removes what stands over it across more than 300 m. That forest is today's forest on the map, and its trees take their heights from it. The ground can be wrong by a few metres under the forest.
- **Known flaws:** the temples of Roluos lie 11 to 12 km from the middle, where the ground fades into the map, so they stand on its olive landscape. The temples are simple solids, without the reliefs and the inner galleries' detail. Phnom Krom and the Tonle Sap lie outside the 13 km. The water of the medieval ponds changes only every century.
- **Speed** on this Linux machine's graphics card while the map turns over Angkor Wat: 60 frames a second at a phone's size (2.5 to 2.7 ms a frame, 6.5 to 6.6 million triangles in 1250, 1600 and today) and on a large sharp screen (3.4 to 3.5 ms, 9.1 to 9.5 million), most of them the trees of the forest. It has not been measured on an M1 or a real phone.
- **Size:** 14 MB on disk for all dates. Deriving takes about 3 minutes, with the pictures of the old water made in parallel.

## The city of Jerusalem (2026-12-19)

From the walled town over the Gihon spring about 1800 BCE to today in 31 stages: Urusalim of the Amarna letters, the City of David and the first Temple as the Bible tells them, the Assyrian siege, the Babylonian destruction, the return, the Maccabees, Herod's city, the fall of 70, Aelia Capitolina, the Christian city of the Madaba map, the caliph Umar and the Dome of the Rock, the Fatimids, the crusaders, Saladin, the open city of the Mamluks, Suleiman's walls, the new quarters outside them, the Mandate, the divided city of 1948 to 1967, the barrier and today.

- **What is known:** 102 landmarks are placed and sized by published figures, 52 of them on their outlines in OpenStreetMap, and 30 lesser mosques have the place and size they have today. The Ottoman walls follow OpenStreetMap's line, and so do the concrete parts of the barrier. Today's house outlines are those of Overture Maps, about four in five from OpenStreetMap, and the streets are OpenStreetMap's.
- **What is estimated:** both temples, whose place and look come from the Bible, Josephus and the Mishnah, drawn over the rock under the Dome of the Rock; the square mount before Herod after Leen Ritmeyer; the Akra in the Givati car park, after the Israel Antiquities Authority; the Third Wall on the line of today's north wall; the Bronze and Iron Age walls and the Large Stone Structure, whose dates are debated and which the texts attribute. Every house before ours is laid out by rule, as many in each quarter and century as it is thought to have had, with the quarters emptied after 586 BCE and 70. The Jewish Quarter is ruined in 1948 and its houses of today take years from 1969 to 1990; the Mughrabi Quarter ends in 1967. The 28 villages stand where their names remain, and their size is a guess. Olive groves are laid out by chance on the hills west of the watershed, each tree until today's houses come within 25 metres. The graves of the Mount of Olives and the Muslim cemeteries are low pale blocks, one to a lot.
- **Contested ground:** places with a Jewish and a Muslim name carry both (Temple Mount / Haram al-Sharif, Western Wall / al-Buraq Wall). The stages say who held the city in plain terms; the annexation of 1967 and the barrier are given with the UN Security Council's resolution 478 and the International Court of Justice's advisory opinion of 2004, each named as the source. Nothing is said of the city's status today beyond what each side claims.
- **Known flaws:** the houses have flat roofs but no domes on them, which Jerusalem's old houses have. The ground is today's, from a model of roofs.
- **Speed.** On a Linux computer with a graphics card, while the map turns over the Old City, it draws 60 frames a second at a phone's size, 2.2 to 3 ms a frame with 3.6 to 4.1 million triangles, and 3.1 ms with 6.0 million on a large sharp screen. It has not been measured on an M1 or a real phone.
- **Size:** 11 MB on disk for all dates. Deriving takes about 3 minutes.

## The city of Ayutthaya (2026-12-19)

The island capital of Siam, from the town of Ayodhya in 1300 to today in 28 stages: the founding of 1351, the great temples of the 14th and 15th centuries, the palace moved north in 1448, the Portuguese, the sieges of 1548 and 1569, Naresuan, the Dutch and Japanese quarters, Wat Chaiwatthanaram, the French, the city on the water, the fall of 1767, the walls carried off to Bangkok, the old capital as a market town, the Chao Phraya led to the city in 1857, the railway, the Pa Sak led into the moat around 1920, the first bridge of 1943, the restorations, the historical park, World Heritage, the flood of 2011 and today.

- **What is known:** 116 landmarks are placed and sized by published figures where there are any, most of them on their outlines in OpenStreetMap: Wat Phra Si Sanphet, the palace's throne halls, Wat Mahathat, Wat Ratchaburana, Wat Phra Ram, Wat Chaiwatthanaram, Wat Yai Chai Mongkhon, Chedi Phu Khao Thong, Wat Phanan Choeng, Phet Fort, the Front Palace, the elephant kraal, St Joseph's Church, the Dutch lodge and more than 60 lesser temples. Ayutthaya Historical Research (ayutthaya-history.com) gives most dates and sizes that Wikipedia lacks, and the courses of the rivers. The 1,276 ruins that OpenStreetMap maps as buildings become the lesser temples. Today's houses are Overture's, more than half of them Google's.
- **What is estimated:** every house before ours: houses on posts on the island, along the banks and in the foreign quarters, rafts and boats round the island until 1767 and on the Pa Sak until 1975, the market town of the 19th and 20th centuries, and a village round each temple beyond 4.2 km. How full each was is a guess, the walled island thinly built as visitors of the 1680s found it. The rivers before 1857 and 1920 are today's canals made wider (Khlong Bang Ban for the Chao Phraya, Khlong Om and Khlong Hantra for the Pa Sak), and the reach north-west of the island and the moat east of it are land with a narrow cut; their widths are guesses. The lesser temples stand from their precinct's year or a year by rule, a long ruin as a hall and a square one as a stupa twice as high as it is wide. The walls follow the island's banks all round, though the east wall stood further west until about 1580. The foreign quarters are placed from excavations and old maps; their sizes are guesses.
- **Left out:** the Lopburi's new course of the 1970s north of the city, the islets Ko Loi and Ko Chong Lom before their cuts, most of the gates and forts that are gone, and the canals filled after 1767 but for one across the island.
- **Speed** on this Linux machine's graphics card while the map turns over the island: 60 frames a second at a phone's size (1.7 to 2.1 ms a frame, 1.7 to 2.3 million triangles; 1700 has the most) and on a large sharp screen today (2.1 ms, 2.4 million). It has not been measured on an M1 or a real phone.
- **Size:** 8.6 MB on disk for all dates. Deriving takes about 2 minutes.

## The city of Córdoba (2026-12-19)

Roman Corduba, the capital of the Umayyads of al-Andalus and the Castilian city on the Guadalquivir, from the Roman town of 150 BCE to today in 31 stages: Colonia Patricia, the capital of Baetica, the palace of Cercadilla, the Visigoths, the emirate, the Great Mosque and its three enlargements, the caliphate, Madinat al-Zahra and its sack, the taifas and the Almohads, Ferdinand III, the Alcázar of Alfonso XI, the cathedral inside the mosque, the Corredera, the railway, the Civil War, the second bridge, the high-speed train and today.

- **What is known:** 100 landmarks stand on their outlines in OpenStreetMap or are placed from published plans, and are sized by published figures where they exist. The parts of the Great Mosque are placed in today's outline from the lengths of each enlargement and drawn with a new kind, `mezquita`: a hall of naves under rows of tiled gables. In the municipality, today's buildings are the Spanish cadastre's with their years and floors, read by Madrid's code. The ground is IGN's MDT05 at 5 metres.
- **What is estimated:** the suburbs of the 9th and 10th centuries, their extent and how full they were, which follow Ibn Bashkuwal's count of 21 but not any plan, and which empty after the sack of 1013; the line of the walls away from their remains; the Umayyad Alcázar, drawn as a walled palace between the mosque and the river; the forum and the circus; the plans of Madinat al-Zahra's buildings other than the Salón Rico, placed by where their remains lie to about 30 metres; the cathedral's nave, whose length and height are guesses; the gardens, orchards and olive groves; and every house before the 20th century.
- **Known flaws:** the water wheel of the Albolafia stands on the bank, since the shore masks do not show its narrow channel. The ground is today's.
- **Speed** on a Linux computer with a graphics card while the map turns over the old town: 60 frames a second at a phone's size, with 2.0 ms a frame and 4.0 million triangles in 1000, 1.8 ms and 4.0 million in 1700, and 2.0 ms and 4.4 million today, and on a large sharp screen today (2.6 ms, 6.3 million). It has not been measured on an M1 or a real phone.
- **Size:** 11 MB on disk for all dates. Deriving takes about 3 minutes.

## The city of Alexandria (2026-12-19)

The city of Alexander on the coast of Egypt, from the shore before it in 1000 BCE to today in 30 stages: Rhakotis and Pharos, the founding in 331 BCE and the street grid, the lighthouse and the Heptastadion, the Library and the Serapeum, Caesar and Cleopatra, the royal quarter that sank, the Christian city, the Arab conquest, the walled medieval town, Qaitbay's fort, the Ottoman town on the isthmus, the Mahmudiya canal, the bombardment of 1882, the cosmopolitan city and today.

- **What is known:** 92 landmarks, most of today's on their outlines in OpenStreetMap, sized by published figures where they exist. The grid follows Mahmoud el-Falaki's survey of 1866, and the Arab walls pass through the stretch that stands in the Shallalat Gardens. Today's houses are Overture's outlines, with years and heights from GHS-BUILT where they are recent.
- **What is estimated:** the water of each age is today's changed by hand in `geography.yaml`: the sea between the city and Pharos before it silted into the isthmus, the royal quarter, Antirrhodos and the Timonium until 365, Lake Mareotis dry from about 1550 to 1801, Lake Hadra, the canal of Schedia and the Mahmudiya. Their edges can be wrong by 100 m or more. The places of the Library, the Mouseion, the Soma, the Great Synagogue, the Lageion and most temples are known only from ancient writers, and the texts say so. The land that sank lies 5 to 7 m under the sea today and is drawn 2 m above the sea of its time. Every house before today's is made up: on the blocks of the grid inside the Ptolemaic walls, as full as each quarter is thought to have been, thinner inside the Arab walls and empty outside them in the Middle Ages, the Turkish town on the isthmus, villages and farmsteads around the lake. Houses of the 19th century stand where today's came after 1950 on land the city had reached by then. The lesser mosques take Cairo's shapes.
- **Known flaws:** the ancient grid fills every block, so the city before 400 looks evenly dense.
- **Speed** on this Linux machine's graphics card while the map turns over the middle: 60 frames a second at a phone's size (1.3 to 1.4 ms a frame, 1.8 million triangles in 100 BCE and 1.3 million today) and on a large sharp screen (2.1 to 2.2 ms, 2.3 and 1.8 million). It has not been measured on an M1 or a real phone.
- **Size:** 8.4 MB on disk for all dates. Deriving takes a little over 2 minutes.

## The city of Kraków (2026-12-19)

The royal city on the Vistula, from the first farmers on the loess of Nowa Huta in 5300 BCE to today in 30 stages: the Lusatian and Przeworsk villages, the Krakus and Wanda mounds, the Vistulans on Wawel, the capital of Casimir the Restorer, Saint Stanislaus, the Mongols, the charter of 1257, the coronations, Kazimierz and its Jewish town, the Renaissance castle, the court's move to Warsaw, the Deluge, Kościuszko's oath, the Free City and the Planty, the fire of 1850, Galicia, Greater Kraków, the occupation, the ghetto in Podgórze, Nowa Huta, the pope from Kraków and today.

- **What is known:** 96 landmarks stand on their outlines in OpenStreetMap or are placed from published plans, sized by published figures where they exist. The ground is GUGiK's laser-scanned NMT of 2023 and 2025, averaged to 5 metres, with the Copernicus DEM at the edges. The Old Town wall follows the inner edge of the Planty, its standing stretch and towers are OpenStreetMap's, the old arm of the Vistula follows Dietla street, and the dates of today's bridges and the ponds dug later are published ones.
- **What is estimated:** the years of most of today's houses, from their district's era, the satellites' built-up land since 1975 and rules for their floors, and Nowa Huta's first quarters from 1949 to 1960. The houses before today's stand along today's streets from the year the town is thought to have reached them. The settlements before the charter, the farmers' villages of the Neolithic and later, and the villages outside the city are laid out by rule. The years of the Krakus and Wanda mounds are debated; the atlas shows them from 700. The four mounds are taken out of today's ground and drawn as landmarks, so that each shows only from its year. The Płaszów camp's barracks and the Lenin statue's place are rough.
- **Known flaws:** the moat is a band of even width outside the wall, and the Kazimierz wall and the timber bridges over the old arm are placed roughly. The ground is today's, so the quarries of Zakrzówek and Krzemionki and the railway embankments are there in every year.
- **Speed** on a Linux computer with a graphics card while the map turns over the Main Square: 60 frames a second at a phone's size, with 2.0 ms a frame and 4.3 million triangles in 1750 and 1.9 ms and 3.7 million today, and on a large sharp screen today (2.8 ms, 5.4 million). It has not been measured on an M1 or a real phone.
- **Size:** 18 MB on disk for all dates. Deriving takes about 4 minutes, with today's houses made in a forked process.

## The city of Kyiv (2026-12-19)

The capital of Ukraine on the hills above the Dnieper, from the villages of the Bronze Age to today in 31 stages: the hillfort on the Old Kyiv Hill, Oleg's capital, the baptism of Rus' and the Church of the Tithes, Yaroslav's town with St Sophia and the Golden Gate, the caves of the Lavra, the sacks of 1169 and 1240, the Lithuanian and Polish towns of Podil under the castle, the Cossack Baroque, the Pechersk fortress, the fire of Podil in 1811, the chain bridge, the imperial city, 1917, the Soviet capital, the war and Babyn Yar, Khreshchatyk rebuilt, the left bank, independence and today.

- **What is known:** 100 landmarks stand on their outlines in OpenStreetMap or are placed from published plans, and are sized by published figures where they exist. Kyiv is built with Moscow's code: today's houses from OpenStreetMap, with years from rules and GHS-BUILT-S, and the lesser churches under onions. Two shapes are new: the Motherland Monument and the arch of steel bands.
- **What is estimated:** the edge of the town through time, the early settlements and their levels, the villages, the areas of the fires, and the old courses of the Pochaina and a stream of Podil, all drawn by hand from general knowledge of published maps. The houses before ours stand along today's streets. The houses of the Khreshchatyk area without a year take one from 1946 to 1957, the years of the rebuilding. The churches before their Baroque rebuilding, the Chain Bridge's towers and the gone buildings are reconstructions. Only 248 of 127,846 buildings in OpenStreetMap have a `start_date`, and no open data set gives the years of Kyiv's buildings with their outlines.
- **Known flaws:** the ramparts are banks of earth without their palisades and towers. The Chain Bridge is drawn with one main span between two towers, where it had several spans. The ground is today's, so ravines filled in since are drawn as they are now.
- **Speed** on a Linux computer with a graphics card while the map turns over the Upper Town: 60 frames a second at a phone's size, with 2.3 ms a frame and 4.2 million triangles in 1750 and 2.2 ms and 3.9 million today, and on a large sharp screen today (2.8 ms, 6.0 million). It has not been measured on an M1 or a real phone.
- **Size:** 16 MB on disk for all dates. Deriving takes about 4 minutes.

## The city of Copenhagen (2026-12-19)

The capital of Denmark on the Sound, from the fishing beach of 1000 to today in 31 stages: the harbour of Havn, Absalon's castle of 1167, the town's charter, the wall, the capital of the Kalmar Union, the Reformation and the Count's Feud, Christian IV's Børsen, Rundetårn and Christianshavn, the Swedish siege of 1659, the Kastellet, Frederiksstaden, the fires of 1728 and 1795, the battle of 1801, the bombardment of 1807, the ramparts torn down after 1857, the bridge quarters, the free port, the occupation, the Finger Plan, Christiania, the bridge to Sweden and today.

- **What is known:** 128 landmarks stand on their outlines in OpenStreetMap or at published places, sized by published figures where they exist. The castles and palaces on Slotsholmen follow one another in their own years, from Absalon's castle to the third Christiansborg, and the Marble Church stands as a ruin from 1770 to 1894. The town wall, the ramparts, the Kastellet and Vestvolden follow OpenStreetMap. Today's buildings are OpenStreetMap's, about 127,000 of them, with their floors where it gives them. The ground is the Copernicus model of roofs at 30 metres, made bare.
- **What is estimated:** OpenStreetMap gives a year to about 1 building in 18, so the rest take one from their part of the town (`eras`), their floors and use, or GHSL after 1975. The town reaches each place in twelve drawn steps from 1050 to 1935, and houses stand along today's streets from then, half-timbered until brick was required, with yards behind them. The fires of 1728 and 1795 and the bombardment of 1807 end the houses in their outlines. The shores before each fill are estimates: Slotsholmen, Christianshavn, Holmen, the quays of the free port, Sydhavn, Vestamager, Lynetten (1950) and Nordhavn are water until their years, and the lakes are dug in three steps from 1200 to 1610. The villages are laid out by rule with an estimated share of their lots built on in each century. Lost buildings whose outlines are not known, such as the first castles and the town wall's towers, are placed to within tens of metres.
- **Known flaws:** the ground is today's, so the made land stands at today's height in every year, and the levelled ramparts leave no hills in the ground before 1857. After a fire the burned lots stand empty until they are rebuilt, with no ruins.
- **Left out:** the Danish height model (DHM) and building register (BBR) have open terms, but their downloads need a login.
- **Speed** on a Linux computer with a graphics card while the map turns over the middle: 60 frames a second at a phone's size (1.6 ms and 2.3 million triangles in 1900, 1.7 ms and 1.8 million today) and on a large sharp screen today (2.6 ms, 2.8 million). It has not been measured on an M1 or a real phone.
- **Size:** 16 MB on disk for all dates. Deriving takes about 5 minutes on a busy computer.

## The city of Toledo (2026-12-19)

The city on the rock in the bend of the Tagus, from the herders of the Bronze Age on the Cerro del Bú in 1500 BCE to today in 31 stages: the Carpetani, Roman Toletum with its circus and aqueduct, the Visigoths' capital and its councils, Tulaytula and the caliph's fortress, the mosque of Bab al-Mardum, the taifa kingdom, Alfonso VI's conquest of 1085, the translators, the Gothic cathedral, the synagogues, the massacres of 1391, the Catholic Monarchs, the Comuneros, the emperor's city, the court leaving in 1561, El Greco, the decline, the enlightened cardinals, the railway, the siege of the Alcázar in 1936, the new city and today.

- **What is known:** 103 landmarks stand on their outlines in OpenStreetMap or at published places, sized by published figures where they exist. The walls of the rock and of the Arrabal follow OpenStreetMap where they stand. Inside Toledo and six municipalities around it, today's buildings are the Spanish cadastre's, with its years and floors, read by Madrid's code. The ground is IGN's MDT05 at 5 metres.
- **What is estimated:** as in Madrid, the cadastre's round years for old houses, and every house before today's, laid out between today's lanes as full as each quarter is thought to have been. The Carpetani's town, Roman and Visigothic Toletum and the quarter of the Vega Baja are little known, so their extent and how full they were are guesses, and so are the plans of the Visigothic palace, the taifa's palace and the Roman amphitheatre. The walls along the gorge where they are gone, the aqueduct's crossing, the villages, the cigarrales on the hills south of the gorge and the orchards of the Vega and the Huerta del Rey are drawn by hand. Houses around the Alcázar end in ruins in the siege of 1936; how far the damage reached is a guess.
- **Known flaws:** the Tagus is today's in every age, with its weirs, and the ground is today's. In the siege of 1936 only the houses before today's end in ruins; houses of today whose cadastre year is older stand through it. The first stage shows only the hills, as the huts on the Cerro del Bú are not drawn.
- **Speed** on a Linux computer with a graphics card while the map turns over the old town: 60 frames a second at a phone's size (2.1 ms and 4.3 million triangles in 1600, 2.1 ms and 4.1 million today) and on a large sharp screen today (2.5 ms, 5.5 million). It has not been measured on an M1 or a real phone.
- **Size:** 7 MB on disk for all dates. Deriving takes a little over 2 minutes, and reading the cadastre the first time takes a few more.

## The city of Naples (2026-12-19)

The city on the Gulf of Naples, from the Bronze Age villages in 1000 BCE to today in 31 stages: Parthenope on Pizzofalcone, the Greek grid of Neapolis, Roman Puteoli and its port, the eruption of 79, the duchy, the Normans and the Hohenstaufen, the Angevin capital and Castel Nuovo, the Aragonese, the Spanish viceroys and the Via Toledo, Masaniello and the plague of 1656, the Bourbons, the railway of 1839, the Risanamento after the cholera of 1884, the bombs and the Four Days of 1943, and today.

- **What is known:** 107 landmarks stand on their outlines in OpenStreetMap or at published places, sized by published figures where they exist. Today's buildings are OpenStreetMap's, about 221,000 of them, with their floors where it gives them. Istat's census of 2011 gives the periods in which the homes of each census section were built. The ground is TINITALY at 10 metres.
- **What is estimated:** the year of a house within its census period. Older houses take a year after the city reached their place, in twelve drawn steps from the Greek walls to 1940. The houses before today's stand on the same lots, which keeps the Greek grid, as full as the city is thought to have been in each century. The quarters the Risanamento cleared (the Porto, the Pendino and the Mercato) are laid out by rule until about 1890, and older houses where the bombs of 1943 fell end then. The shores before the port, Santa Lucia, the Via Caracciolo and the colmata of Bagnoli, and Lake Agnano before 1870, are drawn by hand to within tens of metres. Parthenope, Puteoli's lower town, the villages and the farms are laid out by rule. The Greek walls follow the edges of the old centre and can be wrong by tens of metres.
- **Known flaws:** the ground is today's, so the coast of Puteoli does not rise and sink with the bradyseism, and the land won from the sea stands at today's height. The census's oldest period ends in 1918, so every house before that takes its year from the growth steps, not from a record.
- **Speed** on a Linux computer with a graphics card while the map turns over the middle: 60 frames a second at a phone's size (1.7 ms and 2.2 million triangles in 1700, 1.9 ms and 2.0 million in 1900, 1.6 ms and 1.4 million today) and on a large sharp screen today (2.6 ms, 2.2 million). It has not been measured on an M1 or a real phone.
- **Size:** 13 MB on disk for all dates. Deriving takes about 4 minutes.

## The city of Tunis and Carthage (2026-12-19)

Two cities on either side of the Lake of Tunis, from 850 BCE to today in 31 stages: the founding of Carthage, the tophet, the empire at sea, the walls across the isthmus, the new harbours, the siege and destruction of 146 BCE, the Roman colony and the second city of the West, Christian, Vandal and Byzantine Carthage, its fall in 698 and the rise of Tunis, the Zaytuna, the Khurasanids, the Almohad Kasbah, the Hafsid capital, the crusade of Saint Louis, Charles V, the Ottomans, the Husainid beys, the protectorate and its canal, independence, Les Berges du Lac, the revolution of 2011 and today. The middle lies over the lake, 7.5 km from both the medina and the Byrsa, so neither city wins.

- **What is known:** 92 landmarks are placed and sized by published figures, most on their outlines in OpenStreetMap, among them the Zaytuna and the mosques, palaces and gates of the medina, the Antonine Baths, the theatre, the amphitheatre, the cisterns and the churches of Carthage, the cathedrals, the Bardo and the forts of La Goulette and Chikly. 107 lesser mosques have the place and size they have today. Today's 197,000 houses outside the medina are Overture's outlines, and the medina's outline, the lake and the streets are OpenStreetMap's.
- **What is estimated:** every house before ours is made up, as many in each quarter and century as it is thought to have had: Punic Carthage and the Megara, Roman Carthage on a grid whose turn is read from today's streets, the medina wall to wall between today's lanes, the Hara, the Kasbah, the faubourgs, the graves of the Jellaz and the villages. Inside the medina today's houses are made up the same way, because the outlines there are blobs over whole blocks. The Punic walls, the wall of 425 and the lost walls of the medina are drawn by hand, and so are the aqueduct's line, the circus and the Hafsid Kasbah. The shores before the land was won (the Marine quarter, the port, the canal's banks, Les Berges du Lac, a dike in the north lake) and the bay of Ariana that the Medjerda's silt closed by about 900 are sketches, with years that can be wrong by decades or centuries. Today's houses take their years from outlines of the city drawn by hand for 1881, 1910, 1935 and 1956, or from satellites. All population figures are estimates. The ground is today's, so the Byrsa keeps the Roman terrace in every age.
- **Speed** on a Linux computer with a graphics card while the map turns at a phone's size: 60 frames a second, 1.6 ms a frame and 1.9 million triangles over the medina today, 1.2 ms and 1.5 million over Roman Carthage in 200. It has not been measured on an M1 or a real phone.
- **Size:** 16 MB on disk for all dates. Deriving takes about 3 minutes.

## Not decided here

Translations of the atlas (French and Swedish exist for World at War's content), a limit for the first load, hosting and CDN provider, the atlas's public URL, and when the model data can be published (it waits on the permission requests).
