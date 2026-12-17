# Atlas at hand

Product and engineering specification. The decisions behind the scope, renderer, hosting and licences are in `docs/plan-webgl-and-world-at-war.md`.

## 1. Product scope

Build a free, public, multilingual atlas of 20,000 years of history of the Earth and its inhabitants, from 20,000 BCE to today. It shows how the land, sea, ice and climate changed, and the people, states, animals and plants that lived there. Cover all continents, oceans, and both poles in the first public release. Combine global reconstructions with finer regional evidence wherever available.

Physical geography covers the whole period. The inhabitants are shown only as far back as the evidence for each layer goes: the states, wars and borders brought in from World at War start at 3000 BCE, while archaeological sites and species can reach further back. Outside its evidence a layer is marked as unmapped, never as empty.

Users can choose a place and date, see the best available reconstruction, and inspect the evidence behind it. The atlas shows where coverage is missing and where sources disagree. Detail varies across regions, dates, and layers.

## 2. Map layers

### The Earth

| Layer | Features and requirements |
| --- | --- |
| Terrain and seafloor | Dated land elevation, seafloor depth, and relief. Use modern terrain as a reference where the reconstruction method supports it. Keep ice-surface elevation distinct from the terrain beneath it. |
| Coastlines and sea level | Land and ocean extent, islands, straits, land bridges, and submerged shelves. Derive shorelines from geographically varying relative sea level and reconstructed terrain. Compare with dated coastal evidence where available. |
| Ice and glaciers | Grounded ice sheets, floating ice shelves, mountain glaciers, and their retreat or advance. Show ice extent and thickness where supported, with distinct symbols for grounded and floating ice. |
| Sea ice | Ice on the sea that lasts through the summer, where a source maps it, with the date of each source. |
| Rivers and inland water | Rivers, drainage basins, lakes, wetlands, and deltas. Derive candidate drainage from terrain and check it against mapped former channels, lake levels, and regional evidence. Preserve documented closed basins and ice-dammed lakes. |
| Landscape (biomes and land cover) | What the land looked like from above, estimated from reconstructed climate and vegetation, with the biome of each place and documented land-cover changes. Show the underlying observations and the uncertainty of boundaries where available. |
| Landscape change | Documented uplift or subsidence, erosion, sediment deposition, eruptions, landslides, and other landform changes. Include mapped human changes such as reservoirs, canals, and reclaimed coastlines when evidence supports their extent and dates. |

### Its inhabitants

| Layer | Features and requirements |
| --- | --- |
| States, wars and borders | States and other polities with their territory, borders, capitals and rulers, and wars with their sides, dates, places and commanders. Draw a border only where the evidence supports a line, and mark disputed, vague and stateless areas as such. |
| Peoples and migrations | Where peoples and language groups lived, and documented or inferred movements. Keep migrations known from written sources apart from those inferred from archaeology, language or genetics. Do not draw a people's range as a state's border. |
| Settlements and archaeological sites | Dated sites and settlements, from camps to cities, with their dating method and the period of use. Show a site's location no more precisely than its source publishes it. |
| Animals and plants | Species ranges and their changes, extinctions such as the megafauna, and the domestication and spread of crops and livestock. Keep dated finds apart from modelled ranges. |

## 3. Map and timeline

- Provide a 3D globe, a flat map, and a searchable text view. Keep the chosen date and layers when moving to another region. Search by the name of a place, physical feature, state, people or event, or by coordinates.
- Let users jump to a date, step through available snapshots, toggle layers, and compare two dates at the same location in synchronized views. Display the effective date of each layer when the selected date falls between source snapshots.
- At 20,000 BCE and other dates between native snapshots, show the nearest supported reconstruction with its actual date, or show a derived estimate with its method. Apply interpolation only where the method is documented and appropriate to the layer. Preserve discrete changes and gaps. Events such as a war, a treaty or a founding keep their own dates and are never interpolated.
- Make each feature or raster sample inspectable. Show its source, date or date range, evidence type, spatial resolution, and available uncertainty. Show alternate reconstructions where the evidence supports more than one interpretation.
- Provide shareable links that preserve location, dates, layers, and release version. Include attribution in embeds and exports. Public exploration works without an account.
- All layers share one timeline from 20,000 BCE to today.

## 4. Sources and reconstruction

Use ICE-7G_NA (the openly licensed successor of ICE-6G_C) and PaleoMIST 1.0 as candidate global reconstructions (PaleoMIST replaced GLAC-1D, which has no licence), GEBCO for modern terrain and bathymetry, GAPSLIP for relative sea-level observations, and NOAA paleoclimate archives for lake-level and environmental records. Add published regional geological surveys and dated observations for independent checks and finer detail. Review each source's geographic and temporal coverage, methods, and licence before import.

For states, wars, borders, peoples and commanders, use World at War (the folder `world-at-war/`): its hand-written content, its borders, drafted from historical-basemaps and corrected by hand, and its regions, coasts, lakes and rivers from Natural Earth. Both outside sources have a source record. Sources for settlements, archaeological sites, animals and plants are not chosen yet. Each needs the same review first.

Preserve native time slices, grid spacing, horizontal coordinate systems, and elevation reference surfaces. Harmonize datums before combining layers. Derive shoreline, terrain, and ice overlays from consistent inputs for each reconstruction. When regional data are used, document where the regional method applies, how it meets the global baseline, and how disagreements are handled.

Show mapped observations, published reconstructions, and atlas-derived estimates with distinct legends. Record unknown uncertainty explicitly. Publish coverage by layer, region, and period so users can distinguish an unmapped area from a documented absence. Keep displayed precision consistent with the evidence. These rules apply to the inhabitants' layers as well: each state, border, range and event carries its source, evidence type and uncertainty.

## 5. Data and software

| Component | Specification |
| --- | --- |
| Data model | Stable IDs for features, versions, sources, and alternative reconstructions. Each record stores its date or interval, original chronology, evidence type, method, source and licence, spatial resolution, uncertainty, and release version. Keep the date the feature describes separate from the date the record changed. |
| Chronology | Use astronomical years internally and BCE/CE in the interface. Preserve model time coordinates and original age units. Convert calibrated years before present only when the source defines its reference epoch. Retain uncalibrated radiocarbon ages in their original form until calibration. |
| Preparation | Use QGIS for visual inspection. Use Python with xarray, GDAL, PROJ, and GeoPandas/Shapely for repeatable imports, coordinate alignment, and geometry validation. Use GRASS GIS for drainage modelling. |
| Storage | The repository holds everything written by hand and everything needed to rebuild the rest: source records, the pipeline, content and translations. Built data goes to static storage behind a CDN, kept as small as possible. Use PostgreSQL/PostGIS only while building, for dated vector features, spatial indexes, and provenance. Store gridded series in Zarr or NetCDF and raster snapshots in Cloud Optimized GeoTIFF. Keep immutable source and release assets in object storage. Keep data that may not be published in the gitignored `data/` directory. |
| Frontend and delivery | Use TypeScript, Vite and React, with React only for panels and controls. The site is fully static, with no running server. Draw the globe and flat map with the project's own WebGL2 renderer, written in plain TypeScript. Ship data rather than pictures: fixed terrain once for all dates, and each date as a small grid of its change, combined on the GPU. Load terrain in levels, coarse first, by viewport and zoom, including the poles. Keep map state independent of the renderer. Check a first-load size budget in the build. |
| Data access | Publish the feature data as documented, versioned static files made at each release, with GeoJSON and GeoParquet exports where licences permit, and a catalogue for raster assets. There is no live query service, so queries are limited to what static files can answer. Document how dates before year 1 are written, and preserve original source metadata. For values at a point, publish the base raster once and each date's change, not a full raster for every date. |
| Release pipeline | Version inputs and transformations. Validate dates, geometry, coverage, citations, and licences before publication. Switch tiles, feature data, and metadata together through an atomic release manifest with rollback. Use Docker and CI for reproducibility, pytest for data checks, and Playwright for browser tests. |

## 6. Licences

`LICENSE` and `NOTICE.md` hold the terms.

- **Code** is GPL-3.0 or later, with two additional terms under section 7: keep the visible credit with its link, and mark changed versions as changed.
- **Content written for the atlas**, and derived products where their sources allow it, is CC BY-SA 4.0.
- **Other people's data** keeps its source's terms, and every product carries the terms of all its inputs. Borders drafted from historical-basemaps stay GPL-3.0. Nothing from a source without recorded permission is published.

The site shows its own credit and every shown source's credit where users see them without opening the source code.
