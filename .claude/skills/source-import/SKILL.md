---
name: source-import
description: Checklist for reviewing and importing a data source. Use when evaluating a new dataset, writing or changing an import script, or adding a source record.
---

# Source import

Source rules: `docs/spec.md` sections 4 and 5. Import keeps the data in its **native** form. Reprojection, resampling, datum shifts and blending happen later in derivation steps that write new assets (see the `datum-harmonization` skill).

## Steps

1. **Review the source before writing code.** Write `sources/<id>.yaml`, one file per upstream version. `SourceRecord` in `pipeline/src/atlas/sources.py` defines the fields. They cover the citation, the licence and its permissions, coverage, time slices, grid, coordinate systems, method and uncertainty. Write `{unknown: <reason>}` for any field the documentation does not state. When reviewing several sources at once, use the `anthropic-skills:deep-research` skill.

   Run `uv run atlas sources` in `pipeline/`. It validates every record and lists publication blockers (an unknown licence, or redistribution that is unknown or forbidden). A blocked source may be imported and used internally, but nothing derived from it may be published until the user records permission in its YAML. For a new source with blockers, tell the user before importing it.

   Done when the record validates and the user knows about any blockers.

2. **Store the original unchanged.** Add the file list (name, URL, provider md5) to a module in `pipeline/src/atlas/importers/` and run `uv run atlas fetch <id>`. It checks each md5, stores the file under `data/raw/sha256/`, and writes `sources/<id>.lock.json` with the SHA-256 and retrieval date. `data/` is the local stand-in for object storage. It is gitignored and never published. A new upstream version becomes a new source record.

3. **Read the data as delivered.** Open NetCDF with `decode_times=False` (the `chronology` skill covers time conversion). Use GDAL or rasterio for rasters and GeoPandas for vectors. Keep the longitude convention, latitude order, nodata value and units the source uses, and write them to the metadata.

4. **Attach provenance to every record.** Write features to `atlas.feature` and `atlas.feature_version` (`db/migrations/`). The table's check constraints reject a row with missing chronology, a mismatched evidence class, inconsistent uncertainty fields or invalid geometry.

5. **Validate.** Write pytest checks for:
   - CRS present, matching the source record
   - coordinate ranges consistent with the stated convention (0 to 360 or -180 to 180)
   - nodata values detected and masked
   - time coordinates monotonic and matching the documented slices
   - vector geometries valid under Shapely. When `make_valid` repairs a geometry, store a flag on the record.

   Done when the checks pass on the full source, not a sample.

## Retiring a source

When a source has to go, for example because its licence does not allow publishing:

1. Remove its module from `pipeline/src/atlas/importers/` and from `importers/__init__.py`, and remove every derivation step and test that reads it.
2. `git rm` its `sources/<id>.yaml` and `.lock.json`. Leave the stored file in `data/raw/`, since other checkouts may still need it.
3. Search the repository for its id and its authors. Remove it from source lists, `ATTRIBUTION` and method texts, `NOTICE.md`, `CLAUDE.md`, the plan and `docs/permission-requests.md`.
4. Derive the products that used it again, so that no catalogue entry or file in the release still names it.
5. Leave a line under its successor's heading below saying what it replaced and why, so nobody imports it again.

## Per-source notes

Add a heading here for each source once it has been reviewed. Note the quirks that its documentation does not make obvious. The full review of GEBCO, GLAC-1D and the ICE-6G_C files the atlas used before ICE-7G_NA, with citations, is `reports/Source review GEBCO ICE6GC GLAC1D.md`.

None of the providers publishes SHA-256 sums. Compute SHA-256 at download and check it against the provider's md5 where one exists.

### gebco-2026

- Two elevation files with identical headers, `GEBCO_2026.nc` (ice surface) and `GEBCO_2026_sub_ice.nc` (bed under Greenland and Antarctic ice). Only the file name tells them apart.
- Ice shelves read about +40 m in the ice-surface file, so a 0 m cut marks them as land. Use the sub-ice file and an ice mask.
- `elevation` has no `_FillValue`. GeoTIFF and ASCII tiles use -32767. TID uses 127, and its `flag_meanings` string is malformed, so take the code table from the PDF documentation.
- Ignore the vertical CRS attribute EPSG:5831 and the TID file's `GeoTransform`. Read the coordinate arrays.
- GEBCO's netCDF files open in GDAL with the `netcdf:<path>:elevation` driver prefix, which gives a north-up grid. Opened without the prefix, GDAL picks the HDF5 driver and returns no georeferencing. The file's origin is 89.99999999999999, not 90.

### ice-7g_na-vm7-1deg

- The default reconstruction since 2026-12-17. It replaced ICE-6G_C (VM5a), which states no licence; its records and importers are in the git history before that date.
- The age is only in the file name, never a time axis. `stgit` is ice thickness. `Topo` is the ice surface on grounded ice and the sea floor under floating ice and ocean, relative to the slice's own sea level. `Topo_Diff` equals `Topo(t) - Topo(0)`.
- There are no land or ice masks, no `orog` and no 10-arc-minute files. `atlas.ice7g_fine` interpolates `Topo` and `stgit` to 10 arc-minutes, rounds them with a Gaussian of half a degree and derives the classes there, because the 1-degree cells show as squares and ruled lines on the map. On the model grid the same rules match ICE-6G_C's provider masks in 98 percent (land) and 99.6 percent (ice) of cells.
- Longitudes are cell centres (0.5 to 359.5), which `atlas.terrain.interpolate_to_grid` takes as they are.
- Borealis gives each file's md5 in its API, so every file is checked. The licence is the Dataverse default, CC0. Peltier's own data page states none (`docs/permission-requests.md`).

### nadi-1, dated-1 and paleogris-1.0

Mapped ice margins that take the place of ICE-7G_NA's edges where they cover a slice (`atlas.ice_margins`). All three are polygon shapefiles, read by `atlas.shapefile` because the pipeline has no GDAL vector drivers.

- NADI-1 is one Zenodo zip with a folder whose name has spaces. Each age has `{age}ka_cal_{OPTIMAL|MIN|MAX}_...`; the atlas uses OPTIMAL. Geographic WGS 84. A slice has hundreds of records, one per ice mass.
- DATED-1's zip and readme come from `store.pangaea.de`, whose directory listing is closed; `?format=textfile` on the data set lists the files. Slices are `TS{age}_{mc|min|max}`, every 1 ka from 25 ka; the atlas uses `mc`, most credible. The projection is DATED-1's own north polar Lambert azimuthal on WGS 84, which `atlas.ice_margins` works in. Some slices have `.CPG` and others `.cpg`.
- PaleoGrIS 1.0 is a Mendeley zip of 2 GB. The importer takes 61 entries by their bytes, as for PaleoMIST: the isochrone polygons, the two LGM polygons and the readme. Window names are irregular (`11.5-11.0` but `9.5-9`), so `WINDOWS` lists them. EPSG:3413. From 10.5-10 ka on, the polygons are maximum extents joined with today's ice, and the young ones have hundreds of rings. There is nothing before 14 ka except the LGM minimum and maximum.
- GLACIMONTIS, the mountain glaciers of the Alps, Pyrenees, Caucasus and New Zealand, stays out because the licence of some of its outlines is unclear.

### paleomist-1.0

- PANGAEA serves one zip of 3.7 GB. `atlas.importers.paleomist` asks for the bytes of `global_grid/reconstruction_0.25_degree.nc` (554 MB, deflated) and the readme alone, inflates them and checks the zip's CRC-32. The offsets are pinned from the zip's central directory; a new zip means new offsets.
- netCDF-4, so xarray's scipy engine cannot read it. Open a variable with GDAL's `netcdf:<path>:<name>` prefix: 33 bands, oldest (80 ka) first, time in years since 1950. Values sit on nodes from -180 to 180, both included, and from 90 to -90.
- `paleo_topography` is `base_topography` plus `ice_thickness`. `base_topography` is RTopo-2's bed minus `sea_level`, the change in sea level since today, so all heights are above the slice's own sea level and a site's relative sea level is `sea_level` itself.
- Only grounded ice is modelled. Today's ice shelves, such as the Ross and the Ronne, are open sea with the sea floor as height, and glaciers outside the great ice sheets are missing. Where the smoothed thickness is too thin to rest on the sea floor, `derivations/paleomist.py` counts it as floating. It adds today's shelves from GEBCO today and at slices where the model's grounding line lies at or seaward of today's (`Today`).
- Files with "a1" in the name are the maximal North American scenario for MIS 3. The atlas uses the default, minimal one.

### glac-1d-pmip4 (replaced)

PaleoMIST 1.0 replaced it on 2026-12-17 because it has no licence. Its review stays in `reports/Source review GEBCO ICE6GC GLAC1D.md`, and its importer, record and lock are in the git history.

### itiner-e-2026

- The site offers one export, written anew each night without a version or a checksum, so a later fetch gives another file. To take a newer one, write a new source record.
- Use the site's export and not the copy on Zenodo, which names no licence. The site's page "About" says CC BY 4.0.
- One GeoJSON feature per line. The file also holds sea lanes, which are another group's simulation with terms of its own, and rivers, most without a source. `atlas.importers.itinere` leaves both out.
- A date of 0 means that nobody knows it, and so does null. Years before 1 CE are negative: -312 is 312 BCE and becomes the astronomical year -311. Only 515 of the 15,187 roads have any date.
- `itinerary` mixes a road's own name ("Via Appia") with the ancient lists of stops that give it ("Tabula Peutingeriana"), separated by commas, with a few spellings of each.

### grip4-2018

- `atlas.derivations.modern_roads` draws classes 1 to 3 of all seven regions and gives each stretch a year. `road_use.py` reads only the regions of `grip.OLD_WORLD`, to see which old roads a road of today still follows.
- It has no dates. Its roads are those of about 1997 to 2015, by country, so what was built later is missing.
- In many countries, such as Brazil, Mexico and Japan, side roads end on a road that has no point there, or a few metres before it. Join them first (`with_junctions` in `modern_roads.py`), or the network falls apart. In Brazil a quarter of it did.
- Europe's shapefile is larger than 2 GB once unpacked, so `atlas.importers.grip` reads it in chunks from a temporary file. Countries are numbers of ISO 3166, and Serbia and Montenegro may still be 891.
- Class 5 (local roads) is dense in some countries and nearly absent in others, so it is left out of comparisons between countries.

### openhistoricalmap-roads-2026

- A start says that there was a road by then, not that it was built then. Peaks in 1925 and 1926 are the numbering of the U.S. Highways, and round years are often those of an old map.
- Overpass answers 200 even when a query runs out of time, and says so in `remark` at the end, so `atlas.importers.ohm_roads` checks that. Ask for one class of road at a time.
- Coverage is very uneven: dense in the United States, Europe and South Africa, and nearly nothing in South America, the Middle East and most of Africa.
- Some roads name a licence of their own in the tag `license`. The importer leaves out those that forbid commercial use or ask for permission.

### viabundus-2.1

- The edges hold land and winter roads, rivers, canals, coasts and ferries. Most have no years of their own, which means the whole period from 1350 to 1650.
- In the table of nodes, a first mention in "the 12th century" is written 1100, so years that end in 00, 50 or 25 are the first of a span. A node is often older than its first mention.
- It covers the Low Countries, Germany, Denmark, Poland and the eastern Baltic. A place outside of that without a road says nothing.

### gapslip-2.1

Full review: `reports/GAPSLIP source review.md`. `atlas.importers.gapslip.read_calibrated` reads the zip as delivered.

- The Zenodo zip is a snapshot of the GitHub repository. The records are split across 293 folders under `sea_level_data/<Region>/<Location>/`, and some locations nest a subregion folder. Each folder has a `data.ods` and a `calibrated.txt`.
- `calibrated.txt` is tab-separated with no header. `CALIBRATED_COLUMNS` in the importer gives its 10 column names.
- The folder `Proxy_Based_Sea_Level` holds 1,943 global deep-sea proxy estimates, not local observations. Exclude it from residuals and from the points layer.
- `indicator_type` is 0 for an index point, -1 for marine-limiting and 1 for terrestrial-limiting, written as both `0` and `0.0`. A limiting point bounds sea level from one side only, so it gives a one-sided residual, not a distance.
- `median_age` is the midpoint of the 2-sigma calibrated range, not a median. `age_uncertainty` is half the width of that range. Radiocarbon ages count from 1950. For non-radiocarbon ages (U-Th, OSL, varves and others) the provider copied the published age unchanged and doubled its error, and the epoch is undocumented. `atlas.importers.gapslip.read_dating_methods` reads `Dating_Method` from `data.ods`, and only the exact value `radiocarbon` counts as 1950. Every other record gets `epoch_assumed: true` in the observation GeoJSON.
- `data.ods` keeps the uncalibrated 14C age with its 1-sigma error and a `Curve` code. Despite its name, `Reservoir_age` holds Marine20 delta-R. In the `data.ods` header, `Region` holds the location name.
- `rsl_upper` and `rsl_lower` are positive offsets from `rsl`, and in some rows the two differ. Records carry no sample elevation, indicative range or reference water level, so RSL cannot be recomputed from GAPSLIP alone.
- Duplicates: Kikaijima appears six times, once per uplift-rate correction, and Bonaparte Gulf and the Sahul Shelf have alternative interpretations. `sample_code` repeats 362 times and is sometimes a made-up ID with trailing spaces, so it is not a key.
- Ages reach 439,400 BP. 1,088 geological rows are older than 21,950 BP, the atlas start.
- `LICENSE.txt` is CC BY-SA 4.0, while the Zenodo metadata says CC BY 4.0. The record takes CC BY-SA 4.0. `GIS/coastlines/` bundles GSHHG under LGPL-3.0. Skip that folder.
- Some regions came from data sets deposited under CC BY-NC 3.0: the Russian Arctic (Baranskaya et al. 2018) and most of Southeast Asia (SEAMIS, Mann et al. 2019). Each such row cites the set's BibTeX key in `references`, so `atlas.importers.gapslip.withheld` finds them by key, not by region. Mendeley Data's API (`data.mendeley.com/public-api/datasets/<id>`) gives a deposit's licence in `data_licence`.
- `references` holds BibTeX keys separated by commas, resolved in `latex/references.bib`. `scatch_datasets/<Region>/readme.txt` says which compilation each region came from.
- The GitHub `v2.2` branch has newer data and no DOI, and it stops publishing `data.ods`. Treat it as a new source record if it is ever released.

### hibbert-2018

- One workbook, `Database_PUBLIC_FINAL.xlsx`, read without a spreadsheet library by `atlas.importers.hibbert2018.read_sheet`. The sheet "Field descriptors" names every column of "Database" by its letter; `COLUMNS` in the importer holds the ones the atlas uses.
- Ages are in ka BP from 1950 for radiocarbon (recalibrated with the 2013 curves) and U-series (recalculated). AAR and OSL ages are copied as published, so their epoch is assumed.
- An index point has a PRSL (column HN) with 2-sigma-like bounds in HQ and HR. Read the bounds: the offsets in HW and HX are negative in 40 rows. Limiting markers have only IA (sea level below) or IB (sea level above). Go by which of the two holds a number: the "Limiting - intertidal" rows of column CJ have only IA, or a word in both.
- The authors' own rejections are in IC (age) and IE (sea level), as "yes", "yes?", "no" or "no?". 817 of 2,616 rows are "yes" or "yes?" in one of them.
- Many of its markers are in GAPSLIP too, under the same lab code (GAPSLIP adds "_1" to repeated rows) or with none. `atlas.derivations.hibbert.duplicates` finds them by code, or by place, age and height.
- About two thirds of the positions are estimated (column L). Figshare's API returns no licence; DataCite says CC BY 4.0.

### world-at-war

Not a download: the source is the folder `world-at-war/`, and `atlas derive world-at-war` builds it first (`atlas.importers.world_at_war`). It has a source record but no lock file.

- `atoms.topo.json` and `atoms-far.json` are one topology cut in two. The second file's arc numbers continue the first one's, and its areas fill in placeholders with `type: null`.
- Years before 1 are written as 10000 minus the year, with a minus sign, so `-9520-00-00` is 480 BCE. Month and day `00` mean unknown, and `99` stands for the end of the year or month. `key_date` turns a key into a number that keeps the order.
- The outlines are simplified and follow modern regions and today's shores. Land without an owner has no polity in the source, which does not mean it was empty.
- Outlines in `peoples.json` are open rings to fill even-odd: some rings are holes, and others partly overlap. They run across bays and lakes. A few migrations jump from 180 W to 180 E.
- Its parts have different terms: borders drafted from historical-basemaps are GPL-3.0, and shapes from Natural Earth are public domain. Both have their own source record.

### sea-ice-index-4

- The atlas takes the month with the least ice: September in the north, February in the south, 30 files each. NSIDC publishes no checksums, so the lock holds the first download's SHA-256.
- Codes: 0 water, 1 ice, 253 coast, 254 land, 255 missing. The area around the pole that the satellites do not see is already ice.
- Narrow water near land shows false ice: the Gulf of Ob has it in all 30 Septembers. NSIDC's guide describes the error (section 6.2). `atlas.derivations.sea_ice.main_pack` keeps only the pack around the pole.
- The ready-made median edges are lines without areas, so the atlas computes the median from the yearly files.

### blue-marble-ng-2004

- The base pictures have one flat colour for open sea, but shallow and muddy water keeps its own. Near river mouths it is as brown as land, so `atlas.derivations.landscape` takes the sea from GEBCO, not from colour.
- NASA publishes no checksums, so the lock holds the first download's SHA-256.

### late-quaternary-environment-4

- Open a variable with GDAL's `netcdf:<path>:<name>` prefix: 72 bands, oldest first, so the present is band 72. Slices are 1,000 years apart back to 22 ka and 2,000 before that. Rows stop at 60 S, and cells off the land hold a huge fill value.
- The biome names misspell "Evergreen". The importer corrects them.
- The climate model misses the green Sahara of the early Holocene. `atlas.derivations.green_sahara` replaces it there with pollen from the sources below. It also misses the larger Sahara of the ice age, which `atlas.derivations.ice_age_desert` takes from `sahara-sahel-boundary-2013`, and the open steppe of ice-age Europe and Siberia, which `atlas.derivations.ice_age_steppe` takes from pollen. Do not correct the model by hand anywhere else.

### namphora-0.3, biome-6000-1 and north-africa-biome-latitudes-2018

- These replaced `african-6k-land-surface-1998` (Hoelzmann et al. 1998) and `sahara-sahel-hydrology-2011` (Lézine et al. 2011) in December 2026. NOAA states no licence for those two, so the atlas does not use them.
- The Zenodo archive of NAMPHORA holds Git LFS pointers, not the CSV files. The importer fetches the files it needs from GitHub's LFS store at the tag `NAMPHORA_v.0.3` and checks each SHA-256 against the pointer's `oid` in the archive (a test does too). Do not fetch the 3.8 GB zip of reference PDFs.
- The site list in `importers/namphora.py` is fixed: fossil sites from 7.5 to 31.5 N and 19 W to 62 E, published or supplied by their authors, without the three copies. `read` fails if the database's own selection no longer matches it.
- The harmonised percentages give aquatics and spores as percent of the land sum, so they can pass 100. Ages come from `recal_median_BP` (IntCal20) or the authors' calibrated ages, never from uncalibrated radiocarbon ages.
- The 44 records "received from authors" come with no terms beyond the database's CC BY 4.0. The paper says contributors gave permission.
- The phytogeographic affinities follow White (1983). A taxon counts as one of the Sahel or the Sudan when that is its driest zone and it is not `Widespread` or `Cosmopolitan`.
- Few dated sites lie north of 18 N: at most 10 count at one time, and none older than 12,000 years. The timing is coarse.
- North-africa-biome-latitudes-2018 (Harrison and Prentice) only checks the result in the tests. The header of its file of today has "Savannah " with a trailing space.
- The BIOME 6000 file ends its lines with a lone carriage return.
- Checked and not used: the rain of DAMP-21ka (Hancock et al. 2024) is as low in the Sahara as the climate model's, and its lake status would keep the Sahara half green in 2000 BCE. The Bristol model that does turn the Sahara green (Hopcroft and Valdes 2022) states no licence and asks for an account. Biomization by plant functional types from NAMPHORA's affinity classes matched BIOME 6000's modern labels at only 30 to 38 of 101 sites, so the atlas uses modern analogues instead.

### sahara-sahel-boundary-2013

- One latitude every 250 years, each a running mean over 1,000 years, with no value after 1.75 ka. Compare with 19 N, the paper's edge of today, and not with the youngest rows, which lie at 17.5 to 18.5 N.
- It describes the edge by dust, so stronger winds count as a larger desert. Between 14 and 12 ka it has the edge 1 to 2 degrees south of today's while dated lakes already show more water in the Sahara. The landscape follows the lakes then.
- Checked against the fixed dunes of GSDS30 (doi:10.5281/zenodo.10441041, CC BY 4.0, 1 GB), which lie 3 to 4 degrees south of today's moving sand from the Atlantic to the Nile.
- Checked and not used: the ice-age vegetation map of Ray and Adams (2001, doi:10.11141/ia.11.2). It puts extreme desert down to 10 N around Chad and Sudan, 2 to 3 degrees beyond the old dunes.

### hyde-3.3

- Utrecht University's own server answers programs with a bot check. Do not work around that. The files come from an unmodified copy on Zenodo, put there for programs (record 23208896).
- Utrecht's page says CC BY 4.0 and the files themselves CC BY 3.0. Both allow publishing with attribution.
- Open a variable with GDAL's `netcdf:<path>:cropland` prefix: 126 bands, north-up. Values are square kilometres per cell, not shares. Time is in days from the year 1 with 365 days a year, so the year is days / 365 + 1. Cells off the land hold -9999.
- The shares along the Nile and in Mesopotamia stay below a fifth until 1800, far less than was farmed there. `atlas.derivations.farmland` therefore leaves farmland in deserts as it looks today.
- `rangeland.nc` is not used: much of it is natural grassland that people graze.
- `total_irrigated.nc` is part of the cropland, so it does not count in the land in use (`hyde.USES`). `atlas.derivations.green_sahara` uses it only to find where today's picture shows watered fields.

### glomap-2021

- Open a variable with GDAL's `netcdf:<path>:fice_lgm_extrap` prefix: 12 bands, January first, north-up, longitudes from 0. `fice_lgm_extrap` is the fraction, continued over land. `fice_lgm` holds 1 for open water and 2 for ice (a fraction of one half or more), with a fill value on land.
- The least ice is in August in the north and February in the south. The months between summer and winter follow a sine curve, so they are not evidence of their own.

### glacial-europe-pollen-2025

- One file of PANGAEA's data set 973049 is enough, and it downloads without an account.
- The shares are 0 to 1, although the headers say percent. Missing values are written "NA".

### legacy-vegetation-1

- Shares are percent, 0 to 100. The files have 1,138 columns; the importer uses "forest [mean of cover in %]".
- A few sites have no ages (12 of 1,287 in Europe, 5 of 446 in Asia) and are left out.

### global-dam-watch-1.0

- The licence, CC BY 4.0, stands only in the technical documentation, section 4.1. The authors ask people not to put the whole database in its original format on other websites, so it stays in `data/raw/`.
- `LAKE_CTRL` marks only some of the natural lakes with a dam. Nearly every reservoir with a dam of 10 metres or lower is one too, and so are the names in `reservoirs.NATURAL`.
- `YEAR_DAM` and `PRE_YEAR` are -99 where unknown. `PRE_YEAR` means built before that year.
- The Toshka Lakes and Aydar are not in it, since no dam made them. `reservoirs.SPILLED` holds them.

### openstreetmap-centro-2026, openstreetmap-turkey-2026, openstreetmap-egypt-2026, openstreetmap-india-north-2026, openstreetmap-kanto-2026, openstreetmap-iran-2026 and openstreetmap-portugal-2026

- Geofabrik keeps only the extracts of 1 January for years, so the records name those. Open them with `osmium.io.File(path, "pbf")`, since the stored names have no ending osmium knows.
- The ODbL's share-alike goes with everything derived from them (`NOTICE.md`).
- The sea lies to the right of a coastline's direction. Many `start_date` values are centuries such as "C16" (`atlas.derivations.city.today.started`).
- India's northern zone tags drains and canals as `water=river` too, such as the Najafgarh drain. `derivations/delhi/river.py` keeps only what touches points in the Yamuna.
- Around Isfahan it has about 13,000 building outlines, a small part of what stands, but nearly every street and lane. Overture Maps adds nothing there, and Microsoft's outlines leave Iran out, so `derivations/isfahan/modern.py` lays out houses between the streets. The Zayandeh Rud is `water=river` with `intermittent=yes` in some stretches and only a middle line in others (`derivations/isfahan/river.py`).
- Around Persepolis it has about 11,000 building outlines, most of them in Marvdasht and its villages, and every street, so the rest of today's houses are laid out by Isfahan's rules. The ruins on the terrace have outlines and names, but `historic=ruins` without `building`. The mountains of rock, such as the cliff of Naqsh-e Rostam, are `natural=cliff` lines.
- Around Shiraz it has about 29,000 building outlines, nearly every house of the old city and the quarters next to it and few elsewhere, so `derivations/shiraz/modern.py` adds houses only in hectares whose outlines cover less than two fifths of what satellites saw. Many monuments have a `wikipedia` tag, which leads to short Persian articles that give their period. The whole Khoshk is a middle line of `waterway=river`.
- Around Susa it has fewer than 400 building outlines, but nearly every street of Shush, so its houses are laid out by the same rules. The Shaur is one line through the whole square, `w404271187`, and the Dez a line without an area. Most lines of water there are ditches (1,719) and canals (125) of the irrigation of our time. The Persian palaces are `historic=archaeological_site` outlines with Persian names.
- Around Luxor (`openstreetmap-egypt-2026`) the ruins of the temples and precinct walls have outlines and most tombs of the Valley of the Kings a point or line, with names in several spellings. The Isheru, the lake of Mut, is a horseshoe, so a point in its middle lies on land. The Nile is one relation (`r2063478`) with its islands as holes, and most ponds in the south-east are basins of the waterworks.
- Around Antakya the Turkish extract has the wall on Mount Silpius (`historic=citywalls`, some lines named `Wall of Justinian`), the citadel, the Iron Gate, remains of the hippodrome and the cave church, but nothing of the walls in the plain. Volunteers mapped nearly every house after the earthquakes of February 2023 from older pictures, so the outlines show the city **before** them. Only about 60 features carry `damage:type=earthquake` or `destroyed:building`. Container towns are `landuse=residential` or `tourism=camp_pitch` with names such as `Konteyner Kent`, `Geçici Yaşam Alanı` and `Geçici Barınma Merkezi`.
- Around Memphis (`openstreetmap-egypt-2026`) nearly every pyramid and most tombs of Saqqara have an outline as `building` with `historic=tomb`, and Djoser's wall, the Gisr el-Mudir and the ruin field of Mit Rahina have lines. The valley temples, harbours and causeways are mostly missing, and the villages have hardly any houses.
- Around Amarna (`openstreetmap-egypt-2026`) the walls of the excavated buildings are 405 lines with `barrier=wall`, the enclosures of the temples have outlines, and the southern tombs are points for their doors. The Nile is the only water with an outline: the Bahr Yussef and the Ibrahimiya canal are lines, and the villages have hardly any houses.
- Around Abydos (`openstreetmap-egypt-2026`) the temples of Seti I and Ramesses II, the Shunet el-Zebib and the wall of Kom es-Sultan are drawn, and of the royal tombs only a point for the cemetery. No canal on the plain has a width, and the fields that pumps water on the desert are missing.

### istat-census-2011-lazio and tinitaly-1.1

- The census counts residential buildings per period and section, not per house. The first period has no start.
- TINITALY is bare ground in tiles of 50 km that overlap by 50 m, named after their south-west corner in UTM 32 (`w50070` starts at 5,000 km north and 700 km east). It has no heights over the water and over most of the lagoon's salt marshes (`derivations/venice/__init__.py` fills them).

### openstreetmap-nord-est-2026

- Geofabrik's extract of north-eastern Italy, for Venice. Its coastline follows only the outer edge of the lagoon's islands, so the Grand Canal and the canals inside them are `natural=water` areas (`water=canal`), and the lagoon also has areas of `water=lagoon`. The salt marshes (barene) are `natural=wetland` with `wetland=saltmarsh`, inside the sea; Venice's derivation makes them land.
- Most bridges in Venice are several short ways of `highway=steps` and `footway` with one name, which join into one line.
- The city's own open data (dati.venezia.it), with the building ages of the old city, sits behind a bot wall that answers scripts with an error page, so the atlas does not use it.

### copernicus-dem-glo-30

- It is a model of the surface, with roofs and treetops. `atlas.derivations.city.terrain` estimates the bare ground from it.
- Tiles of one degree meet with half a cell missing between them, so merge them before reading across a seam.
- Its terms ask for a credit and a sentence about liability, both in `NOTICE.md`.
- It cuts the tops off narrow peaks: Huayna Picchu, 2,693 m high, is 2,550 m in it. `peaked` in `derivations/machu_picchu/` puts such a peak back. Around Peru no finer open model of the ground was found; the Instituto Geográfico Nacional publishes contours of 1:100,000 and map services only.

### ghs-built-s-r2023a

- Square metres of buildings per cell of 100 m, in Mollweide (ESRI:54009), with 65535 for no data. The tiles are zip files that GDAL reads in place.
- Epochs before 2018 come from coarser satellites, so the year of a single cell is an estimate.
- In dry lands mud brick looks like bare earth, and early epochs show far too much. In Herat 65% of today's built ground is there in 1975, though the population has grown almost fivefold since 1979. Compare the share of each epoch with the population before using its years.

### ghs-built-h-r2023a

- The mean height of what is built in a cell of 100 m, in metres, for 2018 only. The file says 255 is no data. It is low where a tower stands among low houses, so `derivations/cairo/modern.py` varies it from house to house.
- Its tiles have the names and the grid of GHS-BUILT-S: R5_C21 holds Istanbul and R6_C21 Cairo.

### alpage-2026

- One archive with a GeoPackage or shapefile per map of old Paris, in EPSG:2154. Each layer has authors of its own, named in `NOTICE.md`.
- In `Vasserot_1_Bati` the field `BATI` is 1 for a building, 2 for a yard or a garden, and 3 for water or a named garden. The outer quarters have plots only, without buildings.
- The water of `1380_hydro` and later maps stops at each bridge, and leaves out the river beyond the city.
- `Tours_portes` has a tower or a gate per row, in no order along the wall.

### apur-emprise-batie-2025

- Served in pages of features, so one lock file holds several hundred files. The suburbs are a layer of their own, without roofs and slabs and with few years.
- Many years are round ones. "1800" and "1850" mean only that a building is from the period that ends then.
- A slab (`b_dalle`) is a deck over streets or rails, not a house.

### ign-rge-alti-paris

- Bare ground, asked from a map service as one picture of heights. Where it has none the value is -99999.

### openstreetmap-greece-2026

- The whole country from Geofabrik, as it was on 1 January 2026. The western suburbs of Athens have streets but few houses: from Perama to Korydallos about one in ten of those that Overture has, and in Haidari about half. Compare the outlines with the built ground of GHS-BUILT-S per square kilometre before trusting an extract, because the map looks whole from its streets.
- Ruins and foundations are tagged `building` too, so leave out what lies on a `historic=archaeological_site`, or it becomes a block of flats.
- Around Corinth it has 7,600 of the 72,000 buildings that Overture has (`overture-corinth-2026`), nearly all in New Corinth, Loutraki and ancient Corinth, so the houses come from Overture. The Corinth Canal is a middle line (w165079335) and a coastline that runs along both of its banks. The basin of Lechaion is `natural=water` (w327916155).
- Corinth Excavations (American School of Classical Studies at Athens) publishes its plans as shapefiles under CC BY-SA 4.0: city walls, Acrocorinth, structures of each age, Hadrian's aqueduct and the plan of 1829, set on the ground. They fit OpenStreetMap to a few metres. The site corinth.ascsa.net, with the finds, refuses automated requests; the files are on ascsa.edu.gr.
- Around Knossos and Heraklion it has 48,891 outlines in the 26 km square, but OpenStreetMap lists every closed way twice here, once as a line and once as an area, so the real count is about half of that and the houses come from Overture. The walls of Candia are a run of `historic=citywalls` lines named `Ενετικά Τείχη`; six of the seven bastions, the two cavaliers and the Koules are relations (`r5249769` to `r5249774`, `r5251040`, `r5251041` and `r5251038`), and the Sabbionara bastion has neither relation nor area, so `content/knossos/landmarks.yaml` draws it by hand. The excavation at Knossos is mapped room by room as `building` areas, many with English names, which is how the palace is placed. The remains of the Morosini aqueduct are seven unnamed `historic=aqueduct` lines south-east of the city. The Kairatos, the Vlychia and the streams of the plain are lines only, so `derivations/knossos/water.py` gives them widths.

### openstreetmap-iraq-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 87 MB. Around Baghdad it has 77,052 buildings in the 26 km square, against about 430,000 houses in Overture's outlines once their pieces are joined, so the houses come from Overture and the streets, the river, the lakes and the landmarks from here.
- Around Babylon the ruins are `building=yes` or `historic` outlines, some with the walls of single rooms, and the flooded ditch of the temple tower is a pond. The round tanks of Hillah's waterworks are pieces of the river, so `derivations/babylon/river.py` leaves out the small ones.
- Around Samarra the box of the city has only 695 buildings, but the ruins are drawn well: the Great Mosque, Abu Dulaf, al-Ashiq, the palace of the caliphs with its two round basins and the banks of the Qatul canals. The arms of the Tigris above the barrage are tagged as its reservoir, so `derivations/samarra/river.py` counts every large water outside the lake as river.
- Around Mosul the walls of Nineveh are only partly drawn, so `content/nineveh/geography.yaml` takes them from their mounds on the Copernicus model. The Khosr is a chain of lines without a width. Several streets and houses destroyed in 2017 are tagged `building=ruins`, and others are drawn as before the war.

### openstreetmap-beijing-2026

- The municipality of Beijing from Geofabrik, as it was on 1 January 2026. It has streets and lakes but few houses in the lanes of the old city, so the houses come from Overture. The walls and gates of the palace are drawn twice: as `barrier=city_wall` lines and as buildings tagged `building=wall`, so leave the buildings out.
- The moats of the inner city that are covered today are `waterway=river` lines with `tunnel=culvert`, named 护城河（已盖板）.

### openstreetmap-central-russia-2026

- The Central Federal District from Geofabrik, as it was on 1 January 2026, 0.85 GB. Moscow is well mapped. Of the 121,936 buildings around it, 78,243 have `building:levels`, 22,155 a `start_date` and only 1,994 a `height`.
- The Kremlin wall is a multipolygon of 16 pieces between the towers (r17256358), and other pieces of wall are `building=wall`. Some monasteries' whole grounds are `building=monastery`. Leave both out of the houses (`derivations/moscow/modern.py`).
- The Vodootvodny Canal is only `waterway` lines inside the river's area, with no area of its own.

### openstreetmap-northwestern-russia-2026

- The Northwestern Federal District from Geofabrik, as it was on 1 January 2026. St Petersburg is well mapped: of its 181,320 buildings in the 26 km square, 83,205 have `building:levels`, 3,097 a `start_date` and 7,267 a `height`. The coastline of the Gulf is drawn, so the sea comes from it (`shores.sea`).
- The Peter and Paul Fortress's grounds are r227969, the edge of its bastions. Most canals are areas named for the canal, and the Neva's arms are `water=river` areas.
- The city's own register of houses with their years (data.gov.spb.ru, "technical and economic passports of apartment buildings") could not be reached from here and its licence was not checked, so it is not used.

### openstreetmap-sweden-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 0.79 GB. Reading Stockholm's 26 km square the first time takes about 5 minutes. Of its 201,775 buildings 33,431 have `building:levels`, 3,557 a `start_date` and 410 a `height`. The coast is drawn, so the sea comes from it.
- Only one of the five Hötorget towers is a building with its levels and height (w121854817); the map has no such building for the other four.
- Uppsala's 26 km square has 84,402 buildings, but only 39,254 of 30 m² or more: most of the rest are small sheds drawn as `building=yes`, which the size limit of today's houses leaves out.
- Lantmäteriet's ground model of 1 m (STAC collection `dtm-cog`, CC BY 4.0) would show the old shores far better than Copernicus's model of roofs and treetops, but its files need a Geotorget account and a password, so it is not used.

### openstreetmap-shaanxi-2026

- The province of Shaanxi from Geofabrik, as it was on 1 January 2026. It draws the Ming walls of Xi'an as one relation (`r3450809`) with `building=yes` and `barrier=city_wall`, its outer edge the wall's outer face and its inner face a hole, so the line along the wall's middle is its outer ring moved inwards by half the wall's width. The parks on the line of the Tang walls and the Daming Palace's park follow those walls. Han Chang'an's walls are not mapped.

### openstreetmap-jiangsu-2026

- The province of Jiangsu from Geofabrik, as it was on 1 January 2026. It draws the whole ring of Nanjing's Ming walls as `historic=citywalls` lines without `barrier`, and the parts that stand as `barrier=city_wall` lines, so what was pulled down is the ring less what stands (`ming_walls` in `derivations/nanjing/__init__.py`). The `barrier=city_wall` at Pukou across the river (`w161968059`) is a modern copy. The Yangtze is two relations of riverbank (`r2538928` upstream and `r2562596` downstream).

### openstreetmap-south-korea-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 0.27 GB. It has fewer than half of the houses in Seoul's box, so the houses come from Overture.
- The pieces of Hanyang's wall that stand are `barrier=city_wall` lines under three names: 서울 한양도성, 한양도성 and 서울한양도성. The earth walls of Pungnap are `historic=citywalls`.
- Bridges keep their names in `bridge:name`, not `name`, so `todays_bridges` finds none, and Seoul's bridges are written by hand.
- Korea's own data (the building register and the national elevation model of NGII and VWorld) are left out: getting them needs an account, and whether what is derived from them may be published under the atlas's terms is not clear.

### openstreetmap-austria-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 790 MB. Read once, Vienna's 26 km square holds about a million features, which `city.osm` keeps as a pickle. The City of Vienna's border is relation r109166 (`admin_level=4`, name `Wien`); its data cover nothing outside it.
- The pieces of the fortress that still stand, such as the Mölker Bastei, are `barrier=city_wall` lines, some of them unnamed.

### wien-ogd-2026

- The City of Vienna's open data come from its WFS at data.wien.gv.at, layer by layer as GeoJSON in WGS84. Most are CC BY 4.0 with the credit "Datenquelle: Stadt Wien – data.wien.gv.at", but some are CC BY-NC: check each layer's entry in the catalogue.
- The large layers need paging (WFS 2.0.0 with `count`, `startIndex` and a `sortBy` on `OBJECTID`), and only the needed fields (`propertyName`), or the server stops answering.
- In the building periods (`BAUPERIODEDETAILOGD`) the fine period `OBJ_STR` is empty for most buildings. `OBJ_STR2` has the coarse one (30 before 1848, 31 to 1918, 32 to 1945, 33 since), and `BAUTYP` the type of building (1 to 41).
- The building model (`FMZKBKMOGD`) gives `O_KOTE` and `T_KOTE` above Vienna's zero (Wiener Null), not above the sea, so a height is their difference.
- The cadastre of 1829 (`FRANZKATOGD`) has every parcel with its use in `TYP`: houses of stone and of wood, churches, gardens, vineyards, water, and the Linienwall.

### dgm-austria-10m

- One GeoTIFF for all of Austria inside a zip. GDAL reads a window of it without unpacking, but the path needs braces: `/vsizip/{path}/dhm_at_lamb_10m_2018.tif`. Heights are metres above the Adriatic, as measured at Trieste; Wiener Null lies about 157 metres above it.

### openstreetmap-czech-republic-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 914 MB. Prague's 26 km square holds about 820,000 features, which `city.osm` keeps as a pickle. Its cadastral areas are relations with `admin_level=10` (Staré Město r428812, Nové Město r431323 and so on), and the Baroque bastions on the left bank are `barrier=city_wall` lines, most without a name.

### ipr-praha-2026

- IPR Praha's layers come from the ArcGIS open-data hub as GeoJSON in WGS84, CC BY 4.0, credit "datový podklad © IPR Praha". The hub builds the file on request and sometimes answers with a JSON message instead of features; the reader stops on that.
- The age of buildings (`Stáří zástavby`) is the period of the oldest map on which an outline shows (`obdobi`, 11 for the stable cadastre of 1842, down to 0 for 2011 to 2020), not a year of building. A house rebuilt on its old outline keeps the old period. "9+" and the like are only known to be older than the end of a period.
- The floors (`Podlažnosti`) cut a building into parts with their own floors to the cornice and in all, and a roof shape (`strecha`: 1 sloped, 3 flat, 4 mixed, 5 domed). The parts do not match OpenStreetMap's outlines, so the atlas takes the part that covers most of an outline.
- The built-up land of 1840 to 2010 covers only the city of Prague.

### cuzk-dmr5g-prague

- ČÚZK's terrain model DMR 5G, CC BY 4.0, from its ImageServer (`exportImage`) in S-JTSK (EPSG:5514), whose coordinates are negative. Asking for more than about ten million cells at once gives HTTP 500, so the city's square comes in two halves that meet edge to edge. Read them as one grid: two rasters that only touch leave a seam of missing cells between them.

### openstreetmap-malopolskie-2026

- The Lesser Poland Voivodeship from Geofabrik, as it was on 1 January 2026. Kraków's 26 km square holds the whole city with Wieliczka. Most outlines were traced from GUGiK's orthophotos and building layer, so nearly every house is there, but few have a year or floors. Its quarters are relations with `admin_level=11` (Przegorzały r3229676 and so on), and the Planty are one park shaped like a C, with no hole for the Old Town.

### gugik-nmt-krakow

- GUGiK's terrain model NMT, CC BY 4.0 on dane.gov.pl (dataset 2027). Publications must say "Opracowano na podstawie materiałów państwowego zasobu geodezyjnego i kartograficznego".
- The coverage service (WCS `DTM_PL-KRON86-NH_TIFF`) had gaps over about 70 percent of Kraków in December 2026. The atlas takes the sheets instead: the WFS sheet index (`.../NumerycznyModelTerenuEVRF2007/WFS/Skorowidze`, a layer per year `SkorowidzNMT2018` to `SkorowidzNMT2026`) gives each sheet's year, source and `url_do_pobrania` on opendata.geoportal.gov.pl.
- The index mixes two sheet names for the same ground: `7.xxx` sheets of the old local grid and `M-34-...` sheets of the 1:5000 grid of PL-1992. Only the M-34 sheets cover the whole city; take the newest laser-scanned one of each.
- The sheets are ARC/INFO ASCII grids of 1 metre, each about 2.5 km square and several million cells as text. Their cell corners lie on half metres (x 553000.5 and so on), so a 5 metre average must start half a metre in, or two sheets meet with a seam. `importers/gugik_nmt.py` averages each sheet while fetching and keeps a GeoTIFF of 5 metres.

- The region of Kansai from Geofabrik, as it was on 1 January 2026, 337 MB. Japan's outlines were mostly traced from the maps of the Geospatial Information Authority, so nearly every house is there: 691,602 buildings in Kyoto's 26 km square. Reading it takes about 4 minutes, so the city keeps a cache in `data/derived/`.
- Rivers and Lake Biwa are areas tagged `water=river` and `water=lake`. Small reservoirs (`water=reservoir`) are mostly old ponds for the fields, not dams.
- Around Nara it has 716,807 buildings in the 26 km square, so the city needs no Overture. Kofun are areas tagged `historic=archaeological_site`, often with their moats as separate areas of `water=moat`; some outlines take in the moat's bank, so their lengths run longer than published ones. PLATEAU (Flateau) has no files for Nara.

### plateau-kyoto-2023

- One Parquet file of the city of Kyoto from Flateau, which converted PLATEAU's CityGML. 508,000 outlines with `measured_height`, the height of the highest point from the air, and `class`, the structure: written as a code (3001 ordinary, 3002 solid, 3003 and 3004 roofs without walls) in some wards and as words (普通建物, 堅ろう建物, 普通無壁舎, 堅ろう無壁舎) in others. Nothing has a year, a use or floors.
- The outlines are longitude first, whatever the CRS says of its axes. Only the city of Kyoto is in it: Uji, Mukō, Ōtsu and the towns to the south come from OpenStreetMap.
- PLATEAU's terms are the Public Data License 1.0, compatible with CC BY 4.0: say the data were edited and credit the ministry and the City of Kyoto. The finer ground model of the Geospatial Information Authority (5 m) was left out, as copying and publishing what is made from it may need leave under the Survey Act.

### openstreetmap-morocco-2026

- Morocco from Geofabrik, as it was on 1 January 2026, 240 MB. Around Fez it has 13,370 buildings, far fewer than the city has, so the houses come from Overture. It has most of the walls of Fes el-Bali and Fes el-Jdid as 56 `barrier=city_wall` lines in pieces, outlines of the great mosques, schools, gates and forts, and the Mellah as an area. The Wadi Fes is `stream` and `river` lines under several names (`Oued Fes واد فاس`, `Oued Boukrareb`, `Oued Jawahir واد الجواهر`); through the medina it is `tunnel=culvert`, `tunnel=yes` or a `canal` under a road. The royal palace is one outline of 10.7 hectares without its buildings. Around Marrakesh it has 141,578 buildings, most of the medina's among them, but also draws blocks of houses as one. Its 34 `barrier=city_wall` lines (17.6 km) miss stretches in the east and south-east and run past the 18th-century quarter of Sidi Bel Abbes, so `derivations/marrakesh/` clips them by area. The Tensift and the streams from the Atlas are `river` and `stream` lines under several names, some with Tifinagh and Arabic in one `name` (`Tensift ⵜⴰⵏⵙⵉⴼⵜ تانسيفت`, `Río Tensift تانسيفت`). The basins of the Menara and the Agdal are `natural=water` outlines, and the Agdal and the Menara are `leisure=park` outlines.

### openstreetmap-vietnam-2026

- Vietnam from Geofabrik, as it was on 1 January 2026. Its download link redirects to a file with the date in its name, so the importer names that file. Around Hanoi it has fewer than one house in five, and around Huế one in fifty, so the houses come from Overture. The lakes of the emperors' tombs at Huế are tagged `water=basin`, which `city.land` leaves out, so `derivations/hue/water.py` makes basins with a name lakes.
- Myanmar from Geofabrik, as it was on 1 January 2026. Around Mandalay it has 519,714 outlines of houses, more than Overture, so Mandalay takes them from it alone. Around Bagan it has most of the monuments, 1,027 outlines tagged `historic`, `ruins` or `amenity=place_of_worship` and some 440 with nothing but `building=yes`, but few with a year, and names in many spellings. The walls of Old Bagan are `historic=citywalls` lines.
- Around Bagan (`overture-bagan-2026`) 34,179 outlines come from Microsoft and 12,424 from OpenStreetMap. The villages are nearly all Microsoft's.
- The Red River and the Đuống are areas tagged `water=river`, with sandbanks and fields inside the dikes as holes or as land beside them. The dikes are not mapped as such: streets run on them, so `geography.yaml` traces them through points along those streets. Few features carry `start_date`.

### openstreetmap-cuba-2026

- Cuba from Geofabrik, as it was on 1 January 2026. Its download link redirects to a file with the date in its name, so the importer names that file. Around Havana it has nearly every house of the old city, Vedado, Miramar and Marianao, but hardly any on some 5,000 hectares that satellites see as built on: Regla, Guanabacoa, San Miguel del Padrón and the south. `havana/modern.py` takes those from Microsoft's outlines. About one in 4,000 has a `start_date`.
- The reservoirs and quarry ponds are `natural=water` without a `water` tag, and the Almendares and the Jaimanitas `water=river`, so `derivations/havana/water.py` tells what was dry land by the tag. The hills' many ponds are all from the 20th century.
- Streets carry two names, today's and the old one in brackets, such as `Avenida Salvador Allende (Carlos III)`. The names of the old town's streets repeat elsewhere in the province, so `calzadas` in `content/havana/geography.yaml` keeps them within an outline.

### microsoft-buildings-havana-2026

- Microsoft's own files, `GlobalMLBuildingFootprints`, for places where neither OpenStreetMap nor a stored extract of Overture has the houses. `atlas.importers.microsoft_buildings` says how to add a city: a line in `FILES` and a source record. The world is cut by country and by quadkey of level 9. The list of files is `dataset-links.csv`, linked at the end of the updates in the repository's README, which moves with every release. The README does not say how long older releases stay, so keep `data/raw/`.
- The licence is CDLA Permissive 2.0, which the atlas's owner accepted on 2026-12-22. Whoever shares the data must make the agreement's text available with it: name `LICENSES/CDLA-Permissive-2.0.txt` in `NOTICE.md` and link https://cdla.dev/permissive-2-0/ in the city's credits. Overture offers the same outlines under the ODbL.
- The files are gzipped GeoJSON lines although they end in `.csv.gz`. `height` and `confidence` are `null` for every outline around Havana, and `-1` in older releases. No outline says when its picture was taken: the README says 2014 to 2024 in one place and 2014 to 2021 in another.
- Around Havana the outlines follow single houses, with a middle size of 92 square metres, and 80,000 pairs lie less than a metre apart. So they are not joined as Baghdad's pieces are. In the old middle of Guanabacoa they join parts of blocks, which `unmapped` in `derivations/athens/gaps.py` cuts into lots.

### openstreetmap-guatemala-2026

- Guatemala from Geofabrik, as it was on 1 January 2026. Around Tikal it maps the ruins as `building=yes`, many with the structure numbers of the excavators as names and with their outlines turned as the buildings are. Forest is one area over the whole park, and the many streams are dry gullies for most of the year, so the city leaves out `waterway`.
- Overture has only 615 houses around Tikal (`overture-tikal-2026`), 379 of them OpenStreetMap's, which include the ruins.

### openstreetmap-syria-2026

- Syria from Geofabrik, as it was on 1 January 2026. Inside the walls of Damascus and in Midan it has few houses, so the houses come from Overture. Of the walls only the citadel's and a stretch from Bab Kisan to Bab Sharqi are lines; the district of the old city (`r13442508`) follows the rest, but runs up to 100 m outside them in the south-east. The Barada and most canals of the Ghouta are `waterway` lines, many of them unnamed `river`s, and stretches under streets are `tunnel=culvert` or `tunnel=yes`.
- Around Palmyra it has the ruins, tombs and streets in detail but only about 490 buildings, so the houses come from Overture. The Temple of Bel is called `Temple of Baal`, the late Roman wall is several lines named `Justinian wall` with every tower drawn, and the outlines of the tower tombs carry `historic=memorial` and no names. The grounds of the hotel by the Temple of Baalshamin are named `Zenobia Cham Palace`.
- In Aleppo it has about 247,000 building outlines, nearly all of the city, so no other source is needed there. Hardly any has a year or a height, and 218 are `building=ruins`, which `today.outlines` leaves out. The citadel's walls are `w172282698` and the foot of its slope `w311591335`. The Quwayq is a `waterway` line under several names (`نهر قويق`, `Kouwaik River`, `Nahr Quwayq`), a few pieces of it `drain`s or in `tunnel`s; unnamed canals in the south and east belong to irrigation of the late 20th century.

### openstreetmap-lebanon-2026

- Lebanon from Geofabrik, as it was on 1 January 2026. Around Tyre it has about 72,800 building outlines, the camps and the villages too, so no other source is needed there. Hardly any has a year or a height, and the mosques and churches of the old town have no names. The seats of the hippodrome and the ruins of the City Site are `building=ruins`. The outline of the hippodrome is `w313860160`, the old tower by the harbour `w98495076` and Hiram's Tomb `w1336854075`. Older pictures were traced, so buildings that the wars of 2024 and 2026 destroyed may still be in it.

### openstreetmap-jordan-2026

- Jordan from Geofabrik, as it was on 1 January 2026. Of the ruins of Petra it has outlines of the temples, churches, markets and dug houses, and points for about 40 tombs. A tomb's point often lies on the cliff above its front, 15 to 30 metres behind the foot of the rock. `natural=cliff` lines run along the Siq, the Royal Tombs, al-Habis and Umm el-Biyara, and `derivations/petra/relief.py` sharpens the ground along them. In Wadi Musa it has few houses, so they come from Overture.

### openstreetmap-uzbekistan-2026

- Uzbekistan from Geofabrik, as it was on 1 January 2026; its address is under `asia/uzbekistan/`. In Samarkand it has about 111,000 building outlines, most of the city, and the outline of Afrasiab (`w110296439`, a national park of ruins), the hills of Chupan-ata (`w631559749`) and the Registan's madrasas as relations. The Zarafshan, the Siab, the Dargom and the canals are `waterway` lines; the river's wide gravel bed is `water` areas.

### openstreetmap-afghanistan-2026

- Afghanistan from Geofabrik, as it was on 1 January 2026; its address is under `asia/afghanistan/`. In Herat it has about 220,000 building outlines, nearly all of the city, but few with names or years, and the villages of the valley mostly have no name. The citadel is `w421847649`. Many streams of the hills are `intermittent=yes` and dry most of the year, as is part of the Hari Rud. Names are mostly in Persian.

### openstreetmap-turkmenistan-2026

- Turkmenistan from Geofabrik, as it was on 1 January 2026; its address is under `asia/turkmenistan/`. At Merv it has the ramparts and most monuments as areas with names, but only some 700 houses. The Karakum Canal and the small canals and drains are lines without widths. A district is named after the canal too (`r15664092`), so a search by name must also ask for `waterway`.

### openstreetmap-hungary-2026

- Hungary from Geofabrik, as it was on 1 January 2026 (`hungary-260101.osm.pbf`, 306 MB). In the square of Budapest it has about 328,000 building outlines, all of the city, but only about 3,500 with `start_date` and 31,000 with `building:levels`. Around the city the Danube is six `water=river` areas, most without a name, with the islands as holes. The boulevards change their names at every square, so the rings in `geography.yaml` list each name and close the gaps with `close` lines. Bridges are `bridge=yes` ways with the bridge's name, apart from some railway bridges without one. The legion's fortress of Aquincum is `w373297159` and the Walls of Buda are `historic=city_wall` lines.

### openstreetmap-israel-and-palestine-2026

- Israel and Palestine from Geofabrik, as it was on 1 January 2026; its address is under `asia/israel-and-palestine/`. Around Jerusalem it has about 117,000 building outlines. The Ottoman walls of the Old City are `barrier=city_wall` lines; the Temple Mount / Haram al-Sharif, the Dome of the Rock (`w4709536`), al-Aqsa (`w280309331`), the Holy Sepulchre (`w1022672085`) and the Citadel (`r136164`) are areas. The barrier is `barrier=wall` (concrete) and `barrier=fence` lines named "Separation Barrier" or "Separation Wall", about 56 km of wall and 60 km of fence in the city's square. Many old buildings have names in Hebrew, Arabic and English, and few have `start_date`.
- Around Hebron it has only about 11,000 building outlines, against some 90,000 with Overture's, so the houses come from Overture. The mosque with its parts (`w1302827171`, `w1302827163` to `w1302827170`), the Sultan's Pool (`w110072247`) and the houses of the settlements in the centre are mapped, but the tell has no walls and the villages have few names. Points are not kept, so shops, checkpoints and the oak have no place there.
- Israel's own open data (the Survey of Israel, the municipality's GIS) and the Survey of Palestine maps of the Mandate were not used. Their terms for publishing what is derived were not checked.
### openstreetmap-tunisia-2026

- Tunisia from Geofabrik, as it was on 1 January 2026 (`tunisia-260101.osm.pbf`, 83 MB); its download link redirects to the file with the date in its name. Around Tunis it has about 122,000 building outlines and none in the medina, so the houses come from Overture. The Lake of Tunis is the relation `r8031768`, and the two lagoons of the Punic harbours lie inside the coastline. The medina is one area (`w95197171`), and of its walls only a stretch by Bab el Khadra is mapped as `barrier=city_wall`. The Zaghouan aqueduct is a few short pieces at La Malga and by Bab Saadoun.

### openstreetmap-denmark-2026

- Denmark from Geofabrik, as it was on 1 January 2026 (`denmark-260101.osm.pbf`, 480 MB). Within about 13 km of Copenhagen's harbour it has 520,109 building outlines, all of the city, with 52,973 carrying `building:levels` and 26,975 `start_date`. About 38,000 are `allotment_house` huts and 17,000 sheds, which `copenhagen/modern.py` leaves out. The inner harbour lies inside the coastline, so `shores.sea` gives it. The lakes are `Peblinge Sø`, `Sankt Jørgens Sø` and `Sortedams Sø`, and Vestvolden is `r7540831`.
- The Danish height model (DHM) and building register (BBR) on Dataforsyningen have open terms that allow this use, but each download needs a login and a token, so they were left out.

### openstreetmap-zhejiang-2026

- The province of Zhejiang from Geofabrik, as it was on 1 January 2026, 86 MB; its address is under `asia/china/zhejiang/`. Around Hangzhou it has about 35,000 building outlines, a fifth of Overture's, so the houses come from Overture. West Lake is one relation (`r2308774`), its islands holes and its causeways the gaps between its parts. The Grand Canal is `r7338285` with pieces, and the bridges over the Qiantang are highway ways that carry the bridge's name, so `bridge_years` finds them. Of the walls only the Fengshan Water Gate and one short piece are `barrier=city_wall`.
- OpenStreetMap in China is drawn over satellite pictures in WGS 84, but coordinates in Chinese web maps and some articles are in the shifted GCJ-02 system, off by several hundred metres. Take places from OpenStreetMap, not from such maps.

### openstreetmap-shanghai-2026

- The municipality of Shanghai from Geofabrik, as it was on 1 January 2026; its address is under `asia/china/shanghai/`. It has about a fifth of Overture's outlines, and some 300 buildings with a `start_date`. The Huangpu is cut into seven pieces (ids in `content/shanghai/geography.yaml`), and Suzhou Creek is `w8002009`. Small ponds and some creeks have `natural=water` without saying whether they flow.

### openstreetmap-guangdong-2026

- The province of Guangdong from Geofabrik, as it was on 1 January 2026; its address is under `asia/china/guangdong/`. Around Guangzhou it has about 37,500 building outlines, a tenth of Overture's. The Pearl River is several `water=river` relations, and the bridges over it are highway ways that carry the bridge's name.

### openstreetmap-hong-kong-2026

- Hong Kong from Geofabrik, as it was on 1 January 2026; its address is under `asia/china/hong-kong/`. About half of the buildings have a number of floors and about 1,500 a `start_date`. Street names are in `name:en`, since `name` holds Chinese and English together. The large housing estates are areas with a name, which `modern.estates` uses to date their blocks.

### openhistoricalmap-hong-kong-2026

- Everything in a box around the harbour from OpenHistoricalMap's Overpass server, asked once on 2026-12-30. The large bays are relations, so the query needs `rel["natural"="water"]` beside the ways, and `out geom` for the shapes of their members. The pieces of filled sea are `natural=bay`, `strait` or `water` without a `start_date`, and `end_date` is the last year in which each was water. Some 50 large ones have no year, or one that is only that of the last map with water on it, and `content/hong_kong/geography.yaml` gives theirs by id. Years such as 1900 and 1960 often stand for a decade.
- The Hong Kong government's data (data.gov.hk, portal.csdi.gov.hk) has the outline, height and age of every building, and was left out. Its terms allow people to "browse, download, distribute, reproduce, hyperlink to, and print the Data" for any purpose with a credit, but say nothing of changing it or of publishing works made from it, and they ask for an indemnity. Ask the Lands Department before using it.

### openstreetmap-mazowieckie-2026

- The Masovian voivodeship from Geofabrik, as it was on 1 January 2026 (`mazowieckie-260101.osm.pbf`, 288 MB). In the square of Warsaw it has about 285,000 building outlines, with `building:levels` on 86 percent of them but `start_date` on only about 360, so the years come from rules. The Vistula is many unnamed `water=river` areas. The Old Town walls are `barrier=city_wall` lines, listed by id in `geography.yaml`.

### gugik-nmt-warsaw

- GUGiK serves NMT as one file per sheet of the 1:5000 grid, an ASCII grid of 1 metre in EPSG:2180, and no single file for a city. The sheet index is a WFS of the geoportal (`NumerycznyModelTerenuEVRF2007/WFS/Skorowidze`). `importers/gugik_nmt_warsaw.py` lists the newest laser sheet of each place, found there, and averages each to 5 metres while fetching, so the store keeps small GeoTIFFs instead of the ASCII grids. Some sheets give `xllcenter` and others `xllcorner`. The north-east corner of Warsaw's square has no laser sheet of that grid, so Copernicus fills it.

### colouring-london-2026

- The archive is 7.9 GB, mostly a log of edits, so only the bytes of its one table are fetched (`#bytes=a-b` at the end of a URL in `fetch.py`). Nothing in it is compressed.
- It has points and no outlines. `date_year` is mostly the year of the first old map that shows a house: 1890, 1910 and 1930 hold most of them. `modern.py` spreads them over the time before.

### voa-build-period-2026

- Counts are rounded to tens, "-" hides 1 to 4 homes, and the areas are those of 2021. The outlines come in pages from the statistics office's map service.
- York reads the areas of its own box (`YORK_BOX`, 153 of them), in files of their own beside London's. Take `areas(lock, data_dir, names)` for one city only.

### os-terrain-50-2026

- A zip with one zip of ASCII grids per 10 km square. The river lies at -2.3 m and its walls are smoothed over 50 m, so `waters.py` sets the river level and the shader lowers the old banks.
- The Environment Agency's finer LIDAR refused every request on 2026-12-16 (429).
- Edinburgh reads the squares NT16 to NT38 (`mosaic(..., square="nt")`). There the sea lies at 0 and the LiDAR of Scotland fills the middle.
- York reads the squares SE43 to SE76 (`square="se"`). The Environment Agency's server for its LIDAR answered 429 to every request again on 2026-12-30.

### openstreetmap-scotland-2026

- Scotland from Geofabrik, as it was on 1 January 2026. In the square of Edinburgh it has about 435,000 building outlines, the Fife shore included, but only about 500 with `start_date` and 107,000 with `building:levels`. Every closed way comes as a line and an area with the same id. The Flodden and Telfer Walls are `barrier=city_wall` lines, the bridges over the valleys are `bridge=yes` ways of only their open spans (South Bridge has 19 m over the Cowgate), and the Dean Bridge is part of Queensferry Road. Reading the square takes about 2.5 minutes, so the city keeps a cache.

### scottish-lidar-phase-5-dtm

- The Scottish Government's bare ground at 50 cm, one cloud-optimised GeoTIFF per 5 km square in British National Grid, on a public Amazon bucket (`srsp-open-data`). The four of NT27 are 1.43 GB. Files sent in parts have no md5, so the lock holds the first download's SHA-256 only. Reading them with rasterio's decimated read at 2 m takes seconds, from the overviews.
- The sea is nodata: NT27NW is 36% and NT27NE 29% empty, and OS Terrain 50 fills those cells.
- Licence Open Government Licence v3.0, credited as "Crown copyright Scottish Government and Fugro (2021)". Phase 5 was flown in 2020 and 2021 by Fugro for Scottish Power Energy Networks.

### plateau-tokyo-23-wards-2023

- PLATEAU's own CityGML is many gigabytes per ward. Pacific Spatial Solutions' Flateau has the footprints and attributes of the fiscal 2023 models as one Parquet file per ward, which is all the atlas needs. Its files sent in parts have no md5 in their ETag, so their lock holds the first download's SHA-256 only.
- The Parquet's CRS says latitude comes first, but the outlines are longitude first.
- No building of the wards has a year of construction, a roof type or a structure in `building_detail`. `class` tells concrete and steel (`堅ろう建物`) from wood (`普通建物`), and `無壁舎` are roofs without walls. `measured_height` is to the highest point, a ridge included, and about one building in fifteen has none.
- The licence is CC BY 4.0, and PLATEAU's own terms (the Public Data License 1.0) ask that edited data say so and not look like the ministry's own. PLATEAU's FAQ says nobody needs to apply to use the models. The Geospatial Information Authority's elevation tiles were left out: they are basic survey results, and whether publishing a model made from them needs the Survey Act's approval was not clear.

### plateau-osaka-sakai-2022

- Two Parquet files from Flateau, one for the city of Osaka (616,364 buildings) and one for Sakai (307,278), with the same columns, licence and quirks as Tokyo's. Osaka's other neighbours, such as Higashiosaka, Yao and Suita, are not in them, so OpenStreetMap gives their houses.
- Nearly all of Osaka was surveyed in 2017, so what was built since is missing or shows what stood before.
- No building has a year. In Osaka 56,121 have no measured height, 115,132 no use and 117,415 no floors. Flats with shops below (`店舗等併用共同住宅`) are a use of their own that Tokyo does not have.

### openstreetmap-netherlands-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 1.4 GB. Noord-Holland's extract alone misses the south-east corner of Amsterdam's square, around Abcoude and part of the IJmeer. Reading Amsterdam's square takes about 10 minutes, so the city keeps a cache.
- Nearly every building was imported from the BAG, with `ref:bag` and its year as `start_date`: 479,000 of 495,000 in the square. A year of 1005 stands for an unknown one. Canals carry their names on `waterway=canal` lines, while their water areas mostly have none. Ditches are mapped both as lines and as narrow areas.

### 3dbag-2025.09.03

- 369 tiles of GeoPackage, gzipped (not zipped), 794 MB for Amsterdam's square. Table `pand` has `identificatie` (`NL.IMBAG.Pand.` and 16 digits), `oorspronkelijkbouwjaar`, `b3_h_maaiveld` and `b3_dak_type`; the heights of each roof part (`b3_h_50p`, `b3_h_70p`, `b3_h_max`) are in `lod12_2d`. Join on `identificatie`, which is OpenStreetMap's `ref:bag` with leading zeros. Python's sqlite3 reads them after gunzipping to a temporary file.
- The licence is CC BY 4.0 with the credit "© 3DBAG by tudelft3d and 3DGI".

### ahn5-dtm-5m

- 36 sheets of the bare ground at 5 m, float32 GeoTIFFs in EPSG:28992 heights above NAP. Holes under buildings and water hold the largest float32 as nodata, so `importers/ahn.py` masks values above 1e30. CC0.

### overture-cairo-2026 and other cities from Overture Maps

- For cities where OpenStreetMap has few houses. `atlas.importers.overture` cuts one city's box out of a worldwide release, which takes about 2 minutes, and stores it as one Parquet file. To add a city, give it a line in `AREAS` and a source record. `atlas fetch` prints how many outlines come from which dataset under which licence, and the record must name them all.
- Overture deletes a release after about two months. Pin the newest one for a new city, and leave the other cities on theirs. Once a release is gone, the stored file cannot be fetched again, so keep `data/raw/`.
- Outlines found by programs join houses that share a wall, so cut the large ones into lots. They carry no use, and almost never a height or a number of floors.
- In Baghdad, Microsoft's programs cut many houses into pieces of about 50 square metres, 1.3 million of them in the box. `derivations/baghdad/modern.py` joins pieces less than a metre apart, in parallel, which takes about 40 seconds on 128 cores.
- In East Asia most outlines are those of Shi and others (2023), drawn from satellite pictures and offered under CC BY 4.0, which Overture names in each outline's `sources`. In Beijing's box 294,456 of 362,013 come from it, in Xi'an's 146,239 of 279,502, in Seoul's 206,217, beside 192,465 from OpenStreetMap. Credit the authors by name.
- In Damascus 135,570 of the box's outlines come from Microsoft and 95,179 from OpenStreetMap. Many of Microsoft's are pieces of one house, joined as in Baghdad.
- Around Jerusalem (`overture-jerusalem-2026`) 30,803 outlines come from Microsoft and 116,901 from OpenStreetMap. In the Old City Microsoft's programs join whole blocks of houses, so outlines over 1,200 square metres without a name are left out there.
- In Fez (`overture-fez-2026`) 63,217 outlines come from Microsoft and 9,329 from OpenStreetMap. In the medina Microsoft's programs often draw a whole block of houses as one outline, so outlines over 900 square metres without a name are left out there.
- Around Marrakesh (`overture-marrakesh-2026`) 141,450 outlines come from OpenStreetMap and 35,758 from Microsoft. As in Fez, inside the walls only the outlines with a name or a use are kept.

- Around Samarkand (`overture-samarkand-2026`) 122,241 outlines come from Microsoft and 112,711 from OpenStreetMap. Microsoft's fill the villages of the oasis that OpenStreetMap lacks.
- `record` of an outline from OpenStreetMap is its number and version there, such as `w12@3`. It is the same building as the feature `w12` of an extract.
- Around Delhi more than half of the outlines come from Google Open Buildings (`overture-delhi-2026`), and the rest from OpenStreetMap and Microsoft. In the old city they often join a whole block of houses.
- Around Cusco (`overture-cusco-2026`) 119,364 outlines come from OpenStreetMap, 89,088 from Google and 22,785 from Microsoft.
- Around Quito (`overture-quito-2026`) 321,487 outlines come from Google, 159,266 from Microsoft and 158,021 from OpenStreetMap.
- Around Lisbon (`overture-lisbon-2026`) OpenStreetMap is complete north of the Tagus, but south of it Seixal, Almada and Barreiro lack most houses, and Loures in the north some. Microsoft's outlines fill them in (`athens/gaps.py`). The City of Lisbon's own footprints are CC0 and have 14% more outlines than OpenStreetMap inside the city, but neither has a year or a height.
- Around Hanoi (`overture-hanoi-2026`) 533,272 outlines come from Google, 203,103 from Microsoft and 174,604 from OpenStreetMap.
- Around Thebes and Luxor (`overture-thebes-2026`) 85,904 outlines come from Microsoft, 42,402 from Google and 4,896 from OpenStreetMap. Inside `site` of `content/thebes/geography.yaml`, among the ruins, none is taken for a house.
- Around Merv and Bayramaly (`overture-merv-2026`) 77,697 outlines come from Microsoft and 696 from OpenStreetMap. Some are old ramparts and manors, so inside `site` of `content/merv/geography.yaml` none is taken for a house.
- Around Memphis and Helwan (`overture-memphis-2026`) 160,724 outlines come from Microsoft, 88,097 from Google and 3,452 from OpenStreetMap. Programs took pyramids and tombs for houses, so inside `site` of `content/memphis/geography.yaml` none is taken.
- Around Amarna (`overture-amarna-2026`) 75,521 outlines come from Google, 64,706 from Microsoft and 92 from OpenStreetMap. Programs took rocks in the desert and walls of the ruins for houses, so inside `site` of `content/amarna/geography.yaml` none is taken.
- Around Abydos (`overture-abydos-2026`) 168,138 outlines come from Microsoft, 100,545 from Google and 36 from OpenStreetMap. Programs took walls and spoil heaps of the ruins for houses, so inside `site` of `content/abydos/geography.yaml` none is taken.
- Around Babylon and Hillah (`overture-babylon-2026`) 167,933 outlines come from Microsoft and 1,139 from OpenStreetMap. Among the ruins Microsoft's programs took walls that were dug out for houses, so inside `site` of `content/babylon/geography.yaml` only the named ones stay. When the network is slow, reading the box of all 512 files of a release fails again and again. Overture's STAC catalogue (`https://stac.overturemaps.org/<release>/buildings/building/collection.json`) gives the box of each file, and a dataset of only the files that touch the city holds the same outlines.
- Around Samarra (`overture-samarra-2026`) 46,048 outlines come from Microsoft and 695 from OpenStreetMap. Microsoft's programs took banks of the caliphs' palaces for houses too, so inside `site` of `content/samarra/geography.yaml` only what OpenStreetMap has stays.
- Around Mosul (`overture-nineveh-2026`) 183,695 outlines come from Microsoft and 25,706 from OpenStreetMap, none with a year. The programs took walls and mounds of Nineveh for houses, so only houses that OpenStreetMap has too are drawn inside `site` of `content/nineveh/geography.yaml`.
- Around Knossos and Heraklion (`overture-knossos-2026`) 52,283 outlines come from Microsoft and 29,234 from OpenStreetMap, none with a year. Microsoft's fill the villages and the eastern suburbs that OpenStreetMap lacks (`athens/gaps.py`), and nothing untagged is drawn inside `site` or on an `historic=archaeological_site`, so that dug walls do not become houses.
- Around Troy (`overture-troy-2026`) 11,955 outlines come from Microsoft and 4,047 from OpenStreetMap, none with a year. OpenStreetMap has the streams of the plain only as lines, so `derivations/troy/water.py` gives them widths. Its walls of the excavation are tagged as ruins and buildings, and the programs took some for houses, so nothing without tags is drawn inside `site`.
- Around Cahokia and St. Louis (`overture-cahokia-2026`) 112,054 outlines come from Microsoft, 62,644 from OpenStreetMap and 2,744 from Esri Community Maps, whose licence is CC BY 4.0. The city lies on a state line, so `openstreetmap-missouri-illinois-2026` holds two extracts. What crosses the line is in both, sometimes cut, so `derivations/cahokia` keeps the larger piece of each id. The USGS's 1/3 arc-second model still holds the mounds and today's landfills.
- Around Ur and Nasiriyah (`overture-ur-2026`) 68,339 outlines come from Microsoft and 800 from OpenStreetMap, none with a year. OpenStreetMap's mappers drew the walls of the ruins and single steps of the ziggurat as buildings, so nothing is drawn inside `site`. Its hospitals, power stations and refineries are areas of whole grounds, so a landmark there needs a point instead of an `osm` id.
- Around Uruk and al-Khidhr (`overture-uruk-2026`) 14,395 outlines come from Microsoft and 53 from OpenStreetMap, none with a year. Nine lie on the ruins, among them the steps of the ziggurat. The box ends in the south where the city's square does, in the middle of al-Khidhr.
- Around Palmyra (`overture-palmyra-2026`) 9,139 outlines come from Microsoft and 510 from OpenStreetMap, which alone has fewer than 500 houses in the box. Both have ancient walls as buildings, so inside `site` of `content/palmyra/geography.yaml` only those with a use of our time stay. It was read from the one release file that touches the city, found as for Babylon.
- Around Ephesus (`overture-ephesus-2026`) 32,135 outlines come from Microsoft and 6,935 from OpenStreetMap, none with a year. OpenStreetMap has the Küçük Menderes only as a line and the ancient harbour as a marsh (way 183304731), and its ruins are partly buildings, partly bare lines. The Selçuk railway station is only a point.
- Around Bergama (`overture-pergamon-2026`) 18,642 outlines come from Microsoft and 17,473 from OpenStreetMap, none with a year. OpenStreetMap has the ruins on the hill as buildings, so inside `sites` of `content/pergamon/geography.yaml` only those with a use of our time stay.
- Around Olympia (`overture-olympia-2026`) 40,948 outlines come from Microsoft and 8,951 from OpenStreetMap, none with a year. OpenStreetMap has the ruins as buildings, so the outlines inside `sites` of `content/olympia/geography.yaml` are left out.
- Around Sparta (`overture-sparta-2026`) 24,915 outlines come from Microsoft and 1,647 from OpenStreetMap, none with a year. Programs took ruins of Mystras for houses, so the outlines inside `sites` of `content/sparta/geography.yaml` are left out. OpenStreetMap has only 4 km² of the valley's groves, so `derivations/sparta/trees.py` plants the rest by chance.
- Around Antakya (`overture-antioch-2026`) 97,922 outlines come from OpenStreetMap and 19,599 from Microsoft. They show the city before the earthquakes of 2023, old town and all, and hardly any that was destroyed is marked.
- Around Huế (`overture-hue-2026`) 321,220 outlines come from Google, 119,748 from Microsoft and 8,605 from OpenStreetMap.
- Around Mohenjo-daro (`overture-mohenjo-daro-2026`) 43,030 outlines come from Google, 38,135 from Microsoft and 39 from OpenStreetMap. The programs took some excavated walls for houses, so `derivations/mohenjo_daro/modern.py` leaves out those inside the site.
- Around Teotihuacan (`overture-teotihuacan-2026`) 181,102 outlines come from Microsoft, 137,854 from Google and 1,716 from OpenStreetMap.
  - Around Varanasi (`overture-varanasi-2026`) 447,507 outlines come from Google, 166,066 from Microsoft and only 3,184 from OpenStreetMap.
- Around Bangkok (`overture-bangkok-2026`) 832,295 of the 1,280,026 outlines come from Google Open Buildings, 274,716 from OpenStreetMap and 173,015 from Microsoft. Only 1,155 have a height and 21,567 a number of floors. Google's outlines often join a whole row of shophouses into one.
- Around Gyeongju (`overture-gyeongju-2026`) 23,880 outlines come from Shi and others (2023) and 6,672 from OpenStreetMap, which alone has fewer than 7,000 houses in the box.
- Around Alexandria (`overture-alexandria-2026`) 108,780 outlines come from Microsoft, 46,122 from Google and 27,256 from OpenStreetMap. The Mahmudiya canal, filled for a road in 2019 and 2020, is a `man_made=pipeline` line in OpenStreetMap with a short `waterway=canal` stub at its mouth, so `content/alexandria/geography.yaml` draws its water until 2020 by hand.
- Around Nanjing (`overture-nanjing-2026`) 180,480 outlines come from Shi and others (2023) and 51,751 from OpenStreetMap.

- Around Angkor (`overture-angkor-2026`) 84,548 outlines come from Google, 77,241 from OpenStreetMap and 55,566 from Microsoft. Many far out are kitchens, granaries and sheds beside the houses, so `derivations/angkor/modern.py` leaves out the smallest.
- Around Tunis (`overture-tunis-2026`) 257,748 outlines come from Microsoft, 88,822 from Google and 63,689 from OpenStreetMap. In the medina they are blobs over whole blocks, so there only those with a name or a use are kept.
- Around Aksum (`overture-aksum-2026`) 84,979 outlines come from Google and 2,460 from OpenStreetMap, none with a year. OpenStreetMap calls the ancient reservoir Mai Shum a `water=basin`, which `city.land` leaves out, so `derivations/aksum/` adds it.
- Around Great Zimbabwe (`overture-great-zimbabwe-2026`) 24,984 outlines come from Google, 12,066 from Microsoft and only 545 from OpenStreetMap, none with a year. The programs took boulders and walls of the ruins for houses, so `derivations/great_zimbabwe/modern.py` keeps only named or tagged ones inside `ruins`.
- Around Timbuktu (`overture-timbuktu-2026`) 13,308 outlines come from Microsoft and 11,629 from OpenStreetMap. OpenStreetMap alone lacks many houses in the old town and most in the villages on the river.

- Around Hangzhou (`overture-hangzhou-2026`) 188,491 outlines come from Shi and others (2023) and 37,447 from OpenStreetMap.
- Around Shanghai (`overture-shanghai-2026`) 290,089 outlines come from Shi and others (2023) and 80,606 from OpenStreetMap.
- Around Guangzhou (`overture-guangzhou-2026`) 391,106 outlines come from Shi and others (2023) and 37,521 from OpenStreetMap. In the villages inside the city the outlines hold whole blocks or nothing, so `xian/gaps.py` fills many hectares.
- Around Hong Kong (`overture-hong-kong-2026`) 66,013 outlines come from OpenStreetMap and 26,244 from Shi and others (2023).
- Around Lima (`overture-lima-2026`) 666,000 outlines come from Google, 228,844 from Microsoft and 108,399 from OpenStreetMap.
- Around Chan Chan and Trujillo (`overture-chan-chan-2026`) 228,726 outlines come from Google, 72,446 from Microsoft and 8,344 from OpenStreetMap. Some of them are walls and mounds of the ruins, so `derivations/chan_chan/modern.py` keeps only OpenStreetMap's inside `ruins` of `content/chan_chan/geography.yaml`.
- Around Delphi, Amfissa and Itea (`overture-delphi-2026`) 15,045 outlines come from Microsoft and 3,548 from OpenStreetMap, none with a year. The programs took ruins for houses, so the outlines inside `sites` of `content/delphi/geography.yaml` are left out.
- Around Mycenae and Nafplio (`overture-mycenae-2026`) 40,252 outlines come from Microsoft and 7,547 from OpenStreetMap, none with a year. The programs took walls and shelters of the excavations for houses, so `derivations/mycenae/modern.py` leaves them out inside `sites`. The railway of the Peloponnese is `railway=disused` there, and some dry stream beds are drawn as water (`DRY` in `derivations/mycenae/water.py`).
- Around Hebron (`overture-hebron-2026`) 79,126 outlines come from Microsoft and 11,087 from OpenStreetMap, none with a year. In the old town the programs join whole blocks, so nameless outlines over 1,200 square metres are left out there as in Jerusalem, and houses laid out by rule stay.
- Around Jericho (`overture-jericho-2026`) 18,356 outlines come from Microsoft and 9,348 from OpenStreetMap, none with a year. Both took ruins and sheds of the diggers for houses, so the outlines inside `sites` of `content/jericho/geography.yaml` are left out. OpenStreetMap has the hills as nature reserves, which are bare and get no trees.
- Around Sukhothai (`overture-sukhothai-2026`) 59,145 outlines come from Google, 16,630 from Microsoft and 1,604 from OpenStreetMap. The programs took the small stupas of Wat Mahathat for houses, so `derivations/sukhothai/modern.py` leaves out what lies in the grounds of a ruin.
- Around Meroë (`overture-meroe-2026`) 28,856 outlines come from Google, 16,726 from OpenStreetMap and 4,701 from Microsoft, none with a year. The programs took pyramids of the South Cemetery for houses, whose places are useful for just that, since OpenStreetMap lacks them. Inside `site` of `content/meroe/geography.yaml` none is taken for a house.

### inegi-mdt-5m-mexico-city

- INEGI's bare-ground models of 1:10,000 charts, 5 m cells, in UTM zone 14 (EPSG:32614). Each chart is a zip at a URL with its product number (UPC), not its name, so `importers/inegi_ground.py` lists both. Inside is a text file of x, y and height, under a path with backslashes.
- The northern row of charts is LiDAR of 2011; the others come from satellite pictures of 2017 to 2021. Both are of the ground without houses or trees, and both show today's city, which has sunk by up to about 9 m since 1900, so `derivations/mexico_city/lake.py` draws it level.
- INEGI's terms of free use ask for the credit "Fuente: INEGI" with the product's name, a note that the data were changed, and no hint that INEGI endorses the atlas (`NOTICE.md`).

### inegi-mdt-5m-el-tajin

- Ten charts of the same product, eight of 2011 and two of 2016, for the ruins, Papantla, the land south of them and Poza Rica. INEGI has none of the land to the east, the north-east and the west, so `derivations/el_tajin/relief.py` fills it from Copernicus.
- To find which charts exist, choose resolution 5 m and "terreno" in the app at https://www.inegi.org.mx/app/geo2/elevacionesmex/. Its answer names each chart's product number.
- INEGI's program took the pyramids for buildings and left them out. Only the plazas, the terraces and the platform of Building 5 are in the ground, so their heights can be read from it, but no pyramid's.

### openstreetmap-mali-2026

- The whole country from Geofabrik, as it was on 1 January 2026. Around Timbuktu the canal from Kabara is relation 15764188 with its banks as `waterway=canal` lines, and the floodplain of the Niger is areas of `natural=wetland` and `landuse=farmland`. The three great mosques are relation 6859531 (Djinguereber), relation 7500203 (Sankore) and way 308864956 (Sidi Yahya). Few buildings have a name, a use or a year.

### openstreetmap-mexico-2026

- The whole country from Geofabrik, as it was on 1 January 2026, like the other extracts. Reading the 26 km around the Zócalo takes about 4 minutes the first time. Overture has about four times as many outlines there, so the houses come from `overture-mexico-city-2026`.
- Around Teotihuacan it has about 1,700 buildings, among them the platforms of the ancient city as `historic` areas, which `content/teotihuacan/landmarks.yaml` takes its places from. The San Juan is a `waterway=river` line only below the ruins.
- Around Chichen Itza it maps the ruins of the centre as `building` or `historic` areas turned as they are, with the Sacred Cenote and the Xtoloc cenote as `natural=water`. The buildings inside the Initial Series Group and every outer group are missing. For Pisté and the villages Overture has nine times as many outlines (`overture-chichen-itza-2026`), nearly half of them Microsoft's.
- Around Palenque it has the ruins in the centre as `historic=ruins` areas with their names, turned as the buildings are, and few houses of the town. The town's streets are complete. Of the streams of the ruins only the Otulum has a full line, and the river Michol begins as a line two kilometres north of the ruins. Two landmarks to name: way 160083180 is called "Templo XII", but is the temple that INAH calls XII-A. The Tren Maya and the older railway are both `railway=rail`, told apart by their names ("Tren Maya", "Línea FA").
- Around Uxmal it maps the ruins of Uxmal and Kabah as `building` or `historic` areas turned as they are, 109 outlines in all, and nothing of Nohpat, Xcoch, the cisterns, the ponds or the city wall. The village of Santa Elena has its streets and its church, and its houses come from `overture-uxmal-2026`.
- Around Monte Albán and Oaxaca it has only 3,434 buildings, but every street, 240 kilometres of rivers and streams and the plazas. The houses come from `overture-monte-alban-2026`, half from Microsoft and half from Google. The railways are `disused` or `abandoned`, not `rail`, the Atoyac has no name above the city, and the Jalatlaco is the part of the `Río San Felipe` with a `tunnel`.
- Around El Tajín it has the numbered buildings of the park as areas turned as they are, many of them twice, once as a line and once as an area. The mounds outside the park, most ball courts' names and the streams between the buildings are missing. The wood around the ruins is way 333655062. The houses come from `overture-el-tajin-2026`: 106,487 outlines from Microsoft, 49,042 from Google and 13,089 from OpenStreetMap.

### openstreetmap-peru-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 0.24 GB. The Huatanay is a `waterway=river` line named Huatanay, with `tunnel` where it runs under the city. The Saphy and the Tullumayo are covered and have no lines in the old city. Around Cusco the Inca terraces are mostly areas of `historic=archaeological_site`, which `content/cusco/geography.yaml` names by their numbers. The foot of the outer wall of Sacsayhuamán is way 431479258.
- Around Lima the Rímac is a `water=river` area. Most huacas are `historic=archaeological_site` areas that cover the whole site, not the mound, so `content/lima/landmarks.yaml` gives some of them a place of their own. The canals of the valley (Surco, Huatica) are only partly mapped, as `waterway=canal` or `ditch` lines.
- Around Trujillo the palaces of Chan Chan are areas without a building tag, some of them only `barrier=city_wall`, and the Moche is a `waterway=river` line with banks (`water=river` areas) only in part, whose bed `derivations/chan_chan/water.py` widens. The Río Seco at Huanchaco has such areas too, but is dry. Many streets of the hillside quarters are mapped, but few of the houses.

### openstreetmap-ecuador-2026

- The whole country from Geofabrik, as it was on 1 January 2026, like the other extracts. The Machángara is a `waterway=river` line named Río Machángara, with `tunnel` where it runs under the south of the city; the ravines of the old town were filled long ago and have no lines. Way 1384196346, a path up the hill of El Auqui, is tagged `natural=water` by mistake (`NOT_WATER` in `derivations/quito/waters.py`).
- Ecuador's own geodata is not open enough to use. The IGM's base maps at 1:50,000 may not be passed on, its thematic maps of Quito at 1:25,000 are CC BY-NC 4.0, and the city's cadastre is sold.

### openstreetmap-thailand-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 0.31 GB. Geofabrik's server stalled on it several times, and once a proxy answered with a page of HTML that ended up inside the file, so osmium could not read it ("failed to uncompress data"). Fetch it in pieces that can be resumed, look for `<html` in each piece, and fetch again those that have it. The server did not answer for the md5 file, so its lock says `md5_verified: false`.
- It has about a fifth of the outlines that Overture has around Bangkok, so the houses come from Overture. The Chao Phraya's middle line is a `waterway=river` named แม่น้ำเจ้าพระยา. Most canals are lines only, with few widths, and many have pieces under roads with `tunnel=culvert`. The Grand Palace's walls are its outline, tagged `barrier=city_wall`.
- Around Sukhothai it has about 1,600 outlines of houses against 77,379 in Overture, but most of the ruins: 408 with a name or a number of the Fine Arts Department (`K.35`), as outlines or as points, some of them twice. The ramparts of the old city are closed `barrier=city_wall` pieces and the moats and ponds `natural=water`; the north-eastern corner of the outer rampart is missing. The stupas of Wat Mahathat are partly mapped.
- Around Meroë (`openstreetmap-sudan-2026`) the pyramids of the North Cemetery are `building` with `tomb=pyramid`, those of the West Cemetery closed lines with `historic=ruins` and no area, and those of the South Cemetery are missing. The temple of Amun, the Royal Baths, the Sun Temple and Hamadab have outlines. The railway is `narrow_gauge`, which `today.ways` skips unless its tag is changed to `rail` (`line_of_rails` in `derivations/meroe/`).

### openstreetmap-pakistan-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 0.15 GB. Its extracts are in `asia/pakistan/`, not beside the page `asia/pakistan.html` as for other countries, so `asia/pakistan-260101.osm.pbf` does not exist. Around Lahore Overture has about 760,000 outlines, of which 25,193 come from OpenStreetMap, so the houses come from `overture-lahore-2026` and the streets, the Ravi, the walls and the landmarks from here. Names of the motorways and the Metrobus are in Urdu only (`bridge_years` in `content/lahore/geography.yaml`).

### openstreetmap-brandenburg-2026

- Geofabrik's extract of Brandenburg, which holds Berlin too, as it was on 1 January 2026. The extract of Berlin alone would leave the corners of the city's square empty, as they lie in Brandenburg. Reading the 26 km around Werderscher Markt takes a few minutes the first time.

### openstreetmap-koeln-2026

- Geofabrik's extract of the Regierungsbezirk Köln as it was on 1 January 2026. It holds the whole of the city's square. Only 1,273 of 1.12 million buildings carry a year. The finds of the Roman wall are mapped one by one as `historic=citywalls`, many of them in cellars, and most bridges over the Rhine have no name on their ways, so `bridge_years` in `content/cologne/geography.yaml` lists them by number.

### berlin-geoportal-2026

- Layers of the State of Berlin's map services (gdi.berlin.de), each under dl-de/zero-2-0 in its catalogue. The WFS answers GeoJSON in latitude and longitude; `bbox` in EPSG:4326 must be given as latitude first, with the CRS named after it.
- `gebaeudehoehen` has 818,475 parts of buildings in the box, fetched in pages of 50,000 sorted by `gisid`. `hoehe` is metres from the ground to the top, and `role_txt` tells whole buildings from parts, which overlap one another. The atlas takes the outlines from OpenStreetMap and the heights from these parts.
- `gebaeudealter` counts the houses of each block by decade, with everything before 1901 in one class and counts of 1 to 3 as the text "1 - 3". Its `typ` is the block's kind, such as tenements of 1870 to 1918 or estates of the 1960s.
- The maps of "Städtebauliche Entwicklung Berlins seit 1650 in Karten" come as one PNG per year from the WMS at one metre per pixel over a fixed window. The maps before 1880 colour only the town and the land around it. The town wall and the fortress are magenta lines, and public buildings are filled with magenta too. The map of 1945 shows the buildings of the war years in two blues, destroyed and damaged.

### dgm1-berlin-2025

- The state's bare ground at 1 m, one GeoTIFF per 2 km square named after its south-west corner in UTM zone 33. It covers Berlin and about 250 m beyond, so the corners of the square take Copernicus, moved to meet it. The derivation averages the tiles to 5 m.

### openstreetmap-madrid-2026

- The Community of Madrid from Geofabrik, as it was on 1 January 2026, 80 MB. The Manzanares is a `waterway=river` line named Río Manzanares, with `tunnel` where it runs under roads. The Four Towers are mapped by their names of 2026: Torre Cepsa is Torre Moeve.

### catastro-buildings-madrid-2026

- The Spanish cadastre's INSPIRE buildings, one zip per municipality, at a URL with the cadastre's own number and name (28900-MADRID, not INE's 28079). Inside are GML 3.2 files of buildings and building parts in ETRS89 / UTM zone 30 north, encoded as ISO-8859-1. Patios are holes in the outlines.
- A building has `bu-core2d:beginning`, the year of construction, which for old buildings is often the year of a thorough renovation or a round year: in the old town many say 1900. `derivations/madrid/modern.py` draws a year for those. `bu-ext2d:currentUse` gives its use (1_residential, 3_industrial, 4_1_office and so on).
- A part's id is its building's id with `_partN` after it, and it has `numberOfFloorsAboveGround`. Parts below the ground have none above it. A few parts meet their building's outline at points that GEOS cannot node; those buildings keep one height.
- The INSPIRE metadata give CC BY 4.0, credited as "Dirección General del Catastro". The cadastre's older licence of 2016 also allows products made by transforming the data, but not passing on the files, so only the derived buildings are published.

### ign-mdt05-madrid

- IGN's terrain model with 5 m cells from its INSPIRE coverage service, as 16 squares of 7 km. Asked for as `application/asc`, each answer is a MIME message whose first part is an ASCII grid with centimetres; as `image/tiff` the heights are whole metres. The squares only touch, so `derivations/madrid/__init__.py` joins them into one grid before sampling, or a seam of half a cell has no heights.
- Licence CC BY 4.0, credited as "MDT05 CC BY 4.0 scne.es".

### openstreetmap-andalucia-2026

- Andalusia from Geofabrik, as it was on 1 January 2026, 165 MB, for Córdoba, Granada and Seville. The Great Mosque is the relation of the Mezquita-Catedral, and the excavated part of Madinat al-Zahra is a relation of 11 ha, much less than the walled city of 112 ha.

### catastro-buildings-cordoba-2026

- Read like Madrid's: one zip at `14/14900-CORDOBA`, where 14 is the province and 14900 the cadastre's own number for the municipality, not INE's 14021. The municipality reaches from the Sierra Morena to the campiña and covers most of the city's ground.

### ign-mdt05-cordoba

- Read like Madrid's, as 16 squares of 7 km from the corner 327500, 4180500 in UTM zone 30 north (`importers/ign_mdt.py` makes the squares of any corner).

### openstreetmap-cambodia-2026

- The whole country from Geofabrik, as it was on 1 January 2026. Around Angkor the moats, the West Baray and most ponds are areas; the dry barays are areas of `historic=archaeological_site` that hold their banks too, so `content/angkor/geography.yaml` makes them smaller by an `inset`. The walls of Angkor Thom, the royal palace, Angkor Wat and the temples of Jayavarman VII are lines with `historic=citywalls` or `barrier=city_wall`, named by their numbers there. The forest of the park is barely mapped, so the trees come from the model of the surface.

### openstreetmap-ukraine-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 0.85 GB. Of the 127,846 buildings in Kyiv's 26 km square, 40,053 have `building:levels`, 248 a `start_date` and 713 a `height`, so most years come from the rules in `derivations/moscow/modern.py` and GHS-BUILT-S. No open data set gives the years of Kyiv's buildings with their outlines.
- Most Orthodox churches have `denomination=orthodox` or `ukrainian_orthodox` rather than `russian_orthodox`, so `derivations/kyiv/__init__.py` passes its own list of faiths to `churches.minor`.

### openstreetmap-castilla-la-mancha-2026

- Castilla–La Mancha from Geofabrik, as it was on 1 January 2026, 100 MB. Its address redirects to the folder `castilla-la-mancha/` under `spain/`, so the source record names that one. The Tagus is a `waterway=river` line named Río Tajo. The walls of Toledo are `barrier=city_wall` lines, and the gates and bridge towers are buildings with `historic=city_gate`.

### openstreetmap-extremadura-2026

- Extremadura from Geofabrik, as it was on 1 January 2026, for the ground of Sagrajas. It stops at the border with Portugal, 5 km west of Badajoz. The rivers are `waterway=river` lines named Río Guadiana and Río Gévora.

### openstreetmap-valencia-2026

- The Valencian Community, which Geofabrik calls Valencia, as it was on 1 January 2026, for the siege of 1093 and 1094. The old bed of the Turia is a row of parks named Jardí del Túria, and the `waterway=river` line follows the new bed south of the city. Two pieces of the wall of the 11th century are `historic=ruins` named Muralla Àrab.

### catastro-buildings-toledo-2026

- The same INSPIRE buildings of the cadastre as `catastro-buildings-madrid-2026`, for Toledo (45900-TOLEDO by the cadastre's own number) and the six municipalities around it, read by the same code. As in Madrid, many old buildings say 1900.

### ign-mdt05-toledo

- The same MDT05 coverage as `ign-mdt05-madrid`, as 16 squares of 7 km from 398,200 east and 4,398,600 north in UTM zone 30 (`importers/ign_mdt_toledo.py`).

### openstreetmap-sud-2026 and istat-census-2011-campania

- Southern Italy from Geofabrik, as it was on 1 January 2026 (`sud-260101.osm.pbf`, 395 MB). In the square of Naples it has about 340,000 building outlines, but only about 250 with `start_date`, 7,000 with `building:levels` and 6,200 with `height`. The coast is `natural=coastline`, and the long breakwaters of the port are land.
- The census of Campania shares its table of counts (`dati-cpa_2011.zip`) with Lazio's and has its own shapes (`R15_11_WGS84.zip`). `istat_2011.read` takes the region's number, and Naples reads the sections of every commune that its square touches.
- The same extract maps the ruins of Pompeii closely: about 4,400 `barrier=wall` lines (47 km) are the walls of the rooms, nearly all without a height, and about 280 areas with `historic=archaeological_site` and no `building` tag are houses and shops with their old address in the name. The nine regions and the whole town are such areas too. The Vettii, Menander, the Tragic Poet, the theatres and the amphitheatre are relations. The reader keeps no points, and every closed way comes twice, as a line and as an area. The houses of Herculaneum are `building=house`, so leave them out of today's houses. The Circumvesuviana is `railway=narrow_gauge`.

### openstreetmap-isole-2026 and istat-census-2011-sicilia

- Sicily and Sardinia from Geofabrik, as they were on 1 January 2026 (`isole-260101.osm.pbf`). The file lies under `/europe/italy/isole/`, not beside `isole-latest`. In the square of Syracuse it has about 89,000 building outlines, but only 16 with `start_date`, 1,900 with `building:levels` and 15 with `height`.
- Its coastline closes the sea at the bridge to Ortygia, so the canal beside the island is water only in part (`derivations/syracuse/harbours.py` adds the rest by hand).
- The walls of Dionysius are `barrier=city_wall` on the edges of the plateau, 4 lines without a gap of note. The railways that were taken up are there as `railway=abandoned` or `razed`, many of them without a name.
- The census of Sicily shares its table of counts (`dati-cpa_2011.zip`) with Lazio's and has its own shapes (`R19_11_WGS84.zip`).
- Syracuse needs the tiles `w41010` and `e41005` of TINITALY.

### istat-census-2011-toscana

- The census of Tuscany shares its table of counts with Lazio's and has its own shapes (`R09_11_WGS84.zip`, region 9). Florence reads the sections of every commune that its square touches. The ground needs the TINITALY tiles `w48065` and `w48565`.
- Siena reads the same sections and the TINITALY tiles `w48065`, `w48070`, `w47565` and `w47570`, since it lies near a corner of four.

### openstreetmap-nord-ovest-2026, istat-census-2011-lombardia and milan-dbt-2020

- North-western Italy from Geofabrik, as it was on 1 January 2026 (`nord-ovest-260101.osm.pbf`), for Milan. The canals are `waterway=canal` lines and mostly `natural=water` areas too. The ring that was covered in 1929 is not in it.
- The census of Lombardy shares its table of counts with Lazio's and has its own shapes (`R03_11_WGS84.zip`, region 3). Milan reads the sections of every commune that its square touches. The ground needs the TINITALY tile `w50050`.
- The topographic database of the Comune di Milano (dati.comune.milano.it, CC BY 4.0) has 214,233 volumes of buildings with their height above the ground, only inside the commune. A building is several volumes, such as its wings and its stairs. A few heights are 2 metres or less, which are errors or steps, so Milan leaves them out. The shapes are in EPSG:7791 (UTM 32), and the heights are in a table of their own that joins on the volume's number (`importers/milan_dbt.py`).

### istat-census-2011-liguria

- The census of Liguria shares its table of counts with Lazio's and has its own shapes (region 7). Genoa's ground needs the TINITALY tiles `w49045` and `w49050`.
- The region's own terrain of 5 metres is tagged as open data in its INSPIRE records, but they name no licence, so Genoa does not use it.

### istat-census-2011-emilia-romagna

- The census of Emilia-Romagna shares its table of counts with Lazio's and has its own shapes (region 8). Ravenna's ground needs the TINITALY tiles `w49070` and `w49075`.

### openstreetmap-nepal-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 0.41 GB. Kathmandu Living Labs, the Humanitarian OpenStreetMap Team and many others drew nearly every house of the valley: 428,620 buildings in the 26 km square, so `derivations/kathmandu/modern.py` leaves out small unnamed outlines farther than 5, 7 and 9.5 km from the middle to keep the folder at 20 MB. Of the 901,438 buildings in the box that is read, 37,202 have `building:levels`, 10,109 a `start_date` and 559 a `height`, so heights come from GHSL for most.
- The features of the 26 km square are kept in `data/derived/kathmandu-osm-*.pickle` after the first reading, 186 MB.

### catastro-buildings-granada-2026

- Read like Madrid's: one zip at `18/18900-GRANADA` and one for each of 22 municipalities around it, from Albolote to La Zubia, so that the Vega's towns have the cadastre's buildings too. The numbers are the cadastre's own (18900 for Granada), not INE's (18087); `importers/catastro_granada.py` lists them.

### ign-mdt05-granada

- Read like Madrid's, as 16 squares of 7 km from the corner 431500, 4101000 in UTM zone 30 north. The southeast corner reaches the Sierra Nevada at about 2090 metres.

### openstreetmap-india-central-2026

- India's central zone from Geofabrik, as it was on 1 January 2026, for Agra. The northern zone stops short of Agra, though both hold Uttar Pradesh in part, so check which zone holds a city's whole square. Around Agra it has only about 2,800 building outlines against about 410,000 in Overture, nearly all of them Google's and Microsoft's, so the houses come from Overture. The Agra Fort is one outline, `w310318567`, tagged `historic=monument`; its halls are buildings without names, and the coordinates in the Wikipedia list of the Archaeological Survey's monuments name them. The bridges over the Yamuna have no names.
- It holds the whole square of Varanasi too. Most ghats are points or lines there, and the bank is only drawn as the edge of the river's water, so the steps are laid along that edge by `derivations/varanasi/ghats.py`.

### openstreetmap-ireland-2026

- Geofabrik's extract of Ireland and Northern Ireland, as it was on 1 January 2026. Its old address answers with a redirect to `europe/ireland-and-northern-ireland/`, so the record names the new one. Dublin's 26 km square holds about 1.5 million features, and reading them the first time takes about 4 minutes. Of its buildings about a third have `building:levels`, a few hundred a `start_date` and about a thousand a `height`. The coastline comes up the Liffey to the East Link, and the river above it is a `water=river` area.
- The Grand Canal's pieces have no name; the Royal Canal's mostly do. The remains of the city wall are `historic=citywalls` lines.

### niah-buildings-2023

- The National Inventory of Architectural Heritage, CC BY 4.0, from the department's ArcGIS FeatureServer (`NIAHBuildingsOpenData`), not the hub's download, which answered that the file was still being made. The atlas asks for a box around Dublin in pages of 2,000 records as GeoJSON in WGS84, with only the fields it needs. Pages overlap at their edges, so the reader keeps each `REG_NO` once.
- `DATEFROM` and `DATETO` are the span in which a building was built, often 20 to 40 years wide. The inventory lists buildings of interest, mostly from 1700 to 1900; a building it does not list is not known to be later.

### openstreetmap-lithuania-2026

- The whole country from Geofabrik, as it was on 1 January 2026, 207 MB. Vilnius's 26 km square holds 150,923 buildings, many of them sheds and summer houses of the garden plots around the city. Only 32 have a `start_date` and 7,483 `building:levels`, so the years of today's houses come from the eras of `content/vilnius/geography.yaml` and from GHS-BUILT-S. The town wall is not mapped as a line; the Bastion is an area of `historic=fort`.
- Lithuania's terrain model from airborne laser scanning (geoportal.lt) is given out only on order, without an open licence, so Vilnius takes its ground from the Copernicus DEM.

### openstreetmap-henan-2026

- The province of Henan from Geofabrik, as it was on 1 January 2026. Around Luoyang it has about 20,000 buildings, an eighth of Overture's, so the houses come from Overture (`overture-luoyang-2026`). The Luo has outlines through the city but only a middle line east of 112.586 (`w144529870`), and so has the Yi below Longmen (`w144529803`): `derivations/luoyang/waters.py` draws them as strips. The Han and Wei city's palace (`w1060279199`), Jinyong (`w1198845652`) and the precinct of Yongning Temple (`w1198845649`) are areas of `historic=archaeological_site`; its west wall is a line (`w1198845647`).

### openstreetmap-new-york-new-jersey-2026

- Geofabrik's extracts of New York and of New Jersey as they were on 1 January 2026, under `north-america/us/<state>/`. The city's square crosses the Hudson, so both are read. Each extract holds the ways a little beyond its state line, so the derivation keeps the first copy of each feature by its id, and drops the buildings of New Jersey whose middle lies in a building of the city's register.

### nyc-building-footprints-2026

- The city's Building Footprints (NYC Open Data, dataset 5zhs-2jue), about 1.09 million outlines. The old `rows.csv` export no longer answers; the importer asks `/resource/5zhs-2jue.csv` for pages of 50,000 sorted by `objectid`, 22 files in all. The terms say there are no restrictions on the use of open data.
- `construction_year` comes from the tax roll. Before about 2002 most years are round: 1920, 1925, 1930 and 1910 hold far more houses than the years around them, and 1899, 1900 and 1901 stand for "old" in Manhattan and Brooklyn. `modern._spread` spreads both. About one outline in 125 has no year.
- `height_roof` and `ground_elevation` are in feet. `feature_code` 2100 is a building, 5100 one under construction and 1006 a garage or a shed; the importer keeps those three and leaves out the rest.

### usgs-3dep-13-new-york-2026

- The 1/3 arc-second (about 10 m) seamless model of the 3D Elevation Program, in the public domain. Two tiles of one degree, `n41w075` and `n41w074`, cover the square. They are in NAD83 (EPSG:4269) with heights in NAVD88, and each is 10,812 pixels square with an overlap of six pixels; the derivation reads only the window of the city and merges it.

### openstreetmap-dc-maryland-virginia-2026

- Three extracts from Geofabrik, as they were on 1 January 2026: the District, Maryland and Virginia, since the 26 km square around the Mall reaches into both states. A closed way that lies in two extracts comes in both, and in each it can come twice, as a line and as an area with the same id, so `features_of` in `derivations/washington/__init__.py` keeps one of each id and kind of shape.
- OpenStreetMap tags the Potomac, Rock Creek and parts of the C&O Canal all as `water=river`. `derivations/washington/waters.py` keeps the river areas that touch points in the Potomac, the Washington Channel and the Anacostia.

### dc-historic-buildings-2017

- The Hub's download link stores a short JSON page that says the file is being generated, so `importers/dc_historic_buildings.py` asks the FeatureServer for 65 pages of 2,000 features as GeoJSON in WGS84, ordered by OBJECTID. The field names come in mixed case, so it reads them upper-cased.
- 126,809 outlines, nearly all with a year (`MAPYEAR`), most from building permits of 1877 to 1949. `PERMITSSOURCE` names the source: permits, or a map or directory (Hopkins 1887, Boschke 1857, Faetz and Pratt 1874, Baist, Sanborn, the Assessment of Georgetown). A year from a map is the first map that shows a building, so it is a latest year. Buildings older than the permits are few: 364 from 1840 to 1860 and 2,261 from 1860 to 1877.
- The outlines are the District's own of about 2017, not OpenStreetMap's, so `derivations/washington/modern.py` takes for each OSM outline the record that overlaps it most, if it covers half of either.

### usgs-3dep-13-2026

- Four tiles of 1 by 1 degree at 1/3 arc-second (about 10 metres), in NAD83 geographic coordinates and NAVD88 heights. They are in the public domain. Each tile has 6 cells of overlap with its neighbours on every side, so they are merged with rasterio's `merge`, which takes the first value it finds.

### openstreetmap-southern-california-2026

- Southern California from Geofabrik (`socal`), as it was on 1 January 2026, 0.65 GB. Its buildings in Los Angeles County were imported in 2016 and 2017 from the county's LARIAC outlines: 789,000 in the 26 km square around downtown, 93 percent with the assessor's `start_date` and 89 percent with a `height` from the county's laser scans. The assessor's year is that of the main building on a parcel, which may be a rebuilding, and years before 1870 are placeholders, so `derivations/los_angeles/modern.py` trusts none before then. Tall buildings without a year are kept from standing before their time by their height. Reading the square takes about 2.5 minutes the first time; the features are then kept in `data/derived/los_angeles-osm-*.pickle`, 794 MB.

### usgs-3dep-13-los-angeles-2026

- Two tiles of the third-of-an-arc-second 3DEP grid, `n35w119` and `n34w119`, as GeoTIFFs in NAD83 with heights in metres above NAVD88. They join at 34 degrees north, inside the city's square, so `derivations/los_angeles/__init__.py` merges them with rasterio before cutting the square.

### openstreetmap-florida-2026

- Florida from Geofabrik (`north-america/us/florida`), as it was on 1 January 2026, 0.63 GB. Around Miami its buildings were imported in 2016 from the county's outlines, but without their years, so the houses come from the county itself.

### miami-dade-buildings-2026

- The county's ArcGIS service gives the outlines (`BuildingFootprintUBIDFolio_gdb`) as GeoJSON, 2,000 to a page, ordered by OBJECTID, with heights in feet and the roll's year. Ask for `maxAllowableOffset`, because the outlines have three corners at each corner of a house. A page past the last building is empty, and an error comes as JSON with status 200, so `importers/miami_dade_buildings.py` refuses a page without `features`. One page in ten failed that way: take its entry out of the lock file and fetch again, which gets only what the lock lacks.
- A parcel of condominiums has no year there. Its first year comes from the roll (`PaGISView_gdb`), which the service counts by `PARENT_FOLIO`. The roll also names owners, so never ask for all its fields.
- The county publishes the data as is, without a licence. The record calls them public domain because of Florida's public records law (Microdecisions v. Skinner, 2004), but the ruling itself could not be read: its page answers 403 to automated requests. The record says what was read.
- Years such as 9998 stand for unknown. A tower on the parcel of an old house carries the house's year.

### noaa-shorelines-miami

- NOAA's shoreline explorer serves one zip per sheet from `nsde.ngs.noaa.gov`; the older address `nosimagery.noaa.gov` does not answer. A sheet's zip holds the vectors of its whole project in an Access database, which `access-parser` reads through `uv run --no-project --with access-parser`. The field with a shape's name is `f_name` in some projects and `F_NAME` in others.
- The dates in a zip's `.met` files are those of the scan in some, and of the survey in others.

### usgs-3dep-13-miami-2026

- One tile, `n26w081`, in NAD83 with heights in metres above NAVD88. Far out in the ocean it has no data.

### openstreetmap-louisiana-2026

- Louisiana from Geofabrik (`north-america/us/louisiana/`; the old path answers 301), as it was on 1 January 2026. In the square of New Orleans it has about 551,000 building outlines, most of them the city's own footprints, imported in 2013 under CC0, with many sheds and garages. Few have `start_date`. Lake Pontchartrain and the Mississippi are `natural=water` areas, and there is no coastline in the square. The city's own footprints (data.nola.gov) have no years, so they add nothing.

### usgs-3dep-13-new-orleans-2026

- Four tiles of one degree from the USGS's public bucket (`prd-tnm`), NAD83 longitude and latitude, metres above NAVD88. The tiles have no published md5, so the lock holds the first download's SHA-256 only. Most of the city lies below 0, down to about -3 m in Lakeview and New Orleans East, and the levees and floodwalls of today stand out. Lake Pontchartrain lies flat at -0.6 m, and the river has no single level, so the map draws all water at 0.

### openstreetmap-belgium-2026 and openstreetmap-zeeland-2026

- Geofabrik cuts both extracts near the border, so the ground around Sluis is only in Zeeland's. Bruges reads both. A way that crosses the border can be in both, so keep each number once.

### dhmv-2-bruges

- Ask the coverage service for version 1.0.0. Version 2.0.1 wraps its GeoTIFF in a MIME message. Squares of more than a few kilometres at 1 metre time out; `RESX` and `RESY` take one cell of each block without averaging.
- Heights count from the Belgian datum TAW, 2.33 metres below the mean sea.

### onroerend-erfgoed-bruges-2026

- The map service has the outlines but no dates. The web interface filters on one term of its list of dates at a time, 50 buildings to a page, and a wider term also returns the buildings of the narrower ones below it.
- A date can be that of a front, of a core behind it or of a rebuilding. Many outlines are whole blocks or streets, which say nothing of one house.

### openstreetmap-northern-california-2026

- Geofabrik cuts California in two, and "NorCal" (`us/california/norcal`) holds the whole bay. San Francisco's buildings there are the city's own outlines without their years, so the houses come from DataSF.

### datasf-buildings-2026

- DataSF moved from `data.sfgov.org` to `data.sf.gov`, and the old address redirects. The outlines are asked for as CSV, a page at a time, ordered by their id.
- The outlines are of 2010 and carry the number of their lot (`mblr`). The assessor's roll counts flats by lots of their own, which the dataset of parcels maps to the lot on the map (`mapblklot`).
- The roll has the year 1900 for any old house, because the papers burned in 1906. It has no year for land that pays no tax. It also has values and addresses, so ask only for the lot and the year.

### noaa-shorelines-san-francisco

- As for Miami. The vectors of all sheets of a project come with each of its sheets, so one sheet of each project is enough. The surveys of 1852 draw the marshes as water and those of 1853 and 1857 as land with creeks.

### usgs-3dep-13-san-francisco-2026

- One tile, `n38w123`.

### usgs-louisiana-land-2018

- Each year is an item of its own in ScienceBase with one GeoTIFF of 1 (land), 2 (water) and 0 (outside the survey) in UTM zone 15 north. The surveys do not cover the same ground, and those of 1932 and 1956 leave out much land north of the marshes, so `shore_maps_louisiana.py` takes today's water there.
- The maps count open water of any kind. The ponds in the farmland near Abbeville are probably flooded fields.

### openstreetmap-mississippi-2026

- Its coastline ends at 88.33 W, just past the border with Alabama. A box that reaches farther gets a coastline that does not close, and `shores.sea` then takes the land for sea.

### openstreetmap-india-south-2026

- Geofabrik cuts India into zones, and `southern-zone` holds Karnataka, Andhra Pradesh, Telangana, Tamil Nadu, Kerala and Puducherry. Around Hampi it has the outlines of most ruins, but only 2,223 of the 99,000 houses, so those come from Overture (`overture-vijayanagara-2026`, 91,303 from Google and 5,780 from Microsoft).
- Farmland around Hampi is hardly mapped, so `derivations/vijayanagara/land.py` takes level ground without houses or rock as fields. The old course of the Tungabhadra under the reservoir is still there as a line (`w164754264`, `w30735013`), and the reservoir is a relation (`r1593736`).

### rce-paleogeography-2.1

- The service of the RCE gives each map as one GeoJSON. It stops answering when several are asked for at once, so fetch one at a time.
- Each of its layers of watercourses holds those of all dates, so one is enough. They have no names.
- The class `getijdenzone` is ground that the tide covers. The map of 1850 shows the Haarlemmermeer dry, which it was from 1852. The older maps have the ground of the later polders as land or water of their time, and `droogmakerij` only from 1850 on.

### pergamon-digital-map-2-2025

- The map is a set of vector layers in metres on a grid of its own: x is the easting in UTM zone 35N less 515,471, and y the northing less 4,330,665. `importers/pergamon_map.py` reads them.
- Its contour lines have no heights, only a layer for the tens, the fives, the even and the odd metres. `derivations/pergamon/relief.py` finds each line's height from the Copernicus model, which lies about 1.6 metres lower than the numbers printed on the map. The lines were drawn from a grid of about 30 metres, so they need smoothing.
- The repository, its API and the README in the archive say CC BY 4.0. The institute's blog asked readers of an older version to write before publishing it, and that page could not be read on 2026-12-29.

### openstreetmap-bosnia-herzegovina-2026

- The whole country from Geofabrik, as it was on 1 January 2026. Around Sarajevo only 92 of 34,142 buildings carry a `start_date`, so the ground of 1914 in `content/battlefields/sarajevo-1914.yaml` shows today's houses and says so.
- The old bridges are areas with their names, such as the Latin Bridge (w543582059). The governor's residence, the Konak, has no name, and the quay and the streets have the names of today.

### overture-seville-2026

- In Spain, Overture has the buildings of the Instituto Geográfico Nacional (CC BY 4.0) wherever OpenStreetMap has none: 181,223 of the 230,566 around Seville, 172,400 of them with a number of floors. It gives no years.
- The Spanish cadastre has the years, but in December 2026 its Atom download could not be reached. Its web feature service (`ovc.catastro.meh.es/INSPIRE/wfsBU.aspx`) refuses boxes above 4 square kilometres and answers 403 once an address has used up its requests for the hour, which was still so an hour later.

### overture-volubilis-2026

- Around Volubilis 17,743 outlines come from Microsoft and 276 from OpenStreetMap, none with a year. Programs took ruined walls for houses, so `derivations/volubilis/modern.py` leaves out what lies inside `site`.
- In Moulay Idriss Zerhoun the outlines hold a whole block as one or miss it, so its houses are laid out by rule between OpenStreetMap's lanes. In the villages a ragged outline of more than 380 square metres is a block too, and is cut into lots.

### ign-mdt05-seville

- Read like Madrid's, as 16 squares of 7 km. The open pit of the mine Cobre Las Cruces, north-west of the city, has 6,489 cells without a height, so `filled` in `derivations/seville/__init__.py` fills the pit from its rim, as the land lay before the mine.

### openstreetmap-cataluna-2026

- Catalonia from Geofabrik, as it was on 1 January 2026. In the box around Barcelona 518,000 of 690,000 building features have `building:levels`, and few have a `start_date`.

### open-data-bcn-buildings-2026

- Two files of Open Data BCN: how many of the cadastre's buildings each of the 1,068 census sections has from each period, and the outlines of the sections as WKT, in degrees and in EPSG:25831. The periods are before 1901, 1901 to 1940, and decades from 1941 on. The counts come anew each year under a new file name.
- They take the place of the cadastre, whose services failed on 30 December 2026: the zips of `catastro-buildings-*` timed out, and the web feature service, which answers with 5,000 records and 4 km² at most, began to refuse every request and still did so 45 minutes later. If the cadastre answers, take it, because it has the year of each house.

### ign-mdt05-barcelona

- Read like Madrid's, as 16 squares of 7 km from the corner 918350, 4580400. Barcelona lies in UTM zone 31, but the service gives all of mainland Spain in zone 30, so the squares lie turned by about three degrees and just hold the city's square.

### openstreetmap-rheinland-pfalz-luxembourg-2026

- Two of Geofabrik's extracts, as they were on 1 January 2026, because the square around Trier crosses the Mosel and the Sauer into Luxembourg. What crosses the border is in both, so keep each number once.
- The weirs and harbours of today's Mosel are part of its area. Several bridges over the Mosel and the Sauer have no name on their ways, so `bridge_years` in `content/trier/geography.yaml` lists them by number.

### dgm1-rheinland-pfalz-2025 and lod2-rheinland-pfalz-2026

- Both are under dl-de/by-2-0. The credit must read as the state words it, with the year of the data: `©GeoBasis-DE / LVermGeoRP2026, dl-de/by-2-0, www.lvermgeo.rlp.de [data changed]`.
- One file per square (1 km for the ground, 2 km for the buildings), named after its south-west corner in kilometres of EPSG:25832. A name carries the year of the edition (`_2025.tif`), so a new edition will likely have other addresses. There are no checksums, so the lock holds the first download's SHA-256.
- Squares inside Luxembourg do not exist, and those on the border have no data beyond the shared rivers.
- The building files are CityGML 1.0 and 3 GB as text around Trier. `importers/lod2_rlp.py` keeps them gzipped. Many buildings are in parts with their own roofs, and the part's `roofType` counts. The model has no years.
- The ground model is bare ground, with the embankments of today's railways and motorways in it. `without_embankments` in `derivations/city/terrain.py` takes them out.

### openstreetmap-croatia-2026

- The whole country from Geofabrik, as it was on 1 January 2026. The square around Dubrovnik has about 9,000 buildings, the villages too, so no other source is needed there. Hardly any has a year or a height.
- Inside the walls of Dubrovnik one outline is often a whole block of houses, so `derivations/dubrovnik/modern.py` cuts those into lots.
- The bastions and towers of the walls are buildings of their own, and some closed ways come twice, as an outline and as part of a relation. `left_out` in `content/dubrovnik/geography.yaml` names those that the atlas's own walls draw.

### openstreetmap-north-yorkshire-2026

- North Yorkshire with York from Geofabrik. In York's square it has about 141,000 buildings, few with `start_date`. The city's walls are `barrier=city_wall` lines in many short pieces, and the bars, posterns and towers have outlines of their own. Every closed way comes as a line and an area with the same id.
- Wormald's Cut, the arm of the Foss by Leetham's mill, is only a line (`waterway=canal`), so `dug` draws it with a width of its own.

### openstreetmap-fens-2026 and openstreetmap-kent-east-sussex-2026

- Extracts of English counties from Geofabrik, as they were on 1 January 2026, read for `content/shores/fens.yaml` and `romney-marsh.yaml`. The Great Ouse near Bedford lies outside them.
- The Great Ouse has five names from Earith to the sea (`River Great Ouse`, `Great Ouse (Old West River)`, `River Great Ouse or Ely Ouse`, `Great Ouse or Ten Mile River`, `Graet Ouse`), with gaps between them. The shores drop pieces shorter than 4 km, so the files hold such rivers as `lines` with the gaps closed.
- The Sea Bank and the Car Dyke are lines in many pieces under those names. The British Geological Survey's map of deposits at 1:625,000 (Open Government Licence) was looked at for the edge of the Fens and left out: its lines lie up to about 1 km from the edge in OS Terrain 50.

### ign-bd-topo-lyon-2026

- IGN's vector service answers at most 5,000 buildings at a time, so ask in pages sorted by `cleabs`. A building on the edge of two pages can come twice.
- `date_d_apparition` is what an owner told the tax office. Before 1900 most years are round, 1 January 1800 or 1850 above all, and a third of the buildings around Lyon have none. The old quarters stand too late by them.
- Leave out greenhouses (`Serre`) and outbuildings (`Annexe`) by `nature` and `usage_1`. The heights are of the eaves.

### ign-rge-alti-lyon

- As `ign-rge-alti-paris`, every 10 metres. Water has the height of its surface on the day of the flight.

### openstreetmap-rhone-alpes-2026

- Geofabrik's extract of the old region Rhône-Alpes as it was on 1 January 2026. The buildings around Lyon come from the cadastre and few have a year, so the houses are taken from BD TOPO.

### sgu-shore-displacement-1.0

- The bulk download is one GeoPackage of 6.2 GB in a zip of 3.5 GB. SGU's OGC API Features gives the areas of one age that touch a box. Filter with `bp='1200'`, since `bp` is text there. An unknown query parameter such as `bp=1200` is ignored without an error.
- There is no map for 1,100 years before 1950. The Baltic Ice Lake and the Ancylus Lake are class 2, not 1. Class 4, lakes, holds only hollows of the height model and few of the real lakes.
- Areas come whole, so the Baltic reaches far beyond the box. The answer holds the time of asking, which the importer leaves out so that the SHA-256 stays the same.
- Finland and the other countries around rest on heights of 1 to 10 km. Do not use the areas there.

### nls-finland-dem-10m-2019

- The Land Survey's own service needs a key. FUNET keeps the sheets of 2019 open, one GeoTIFF of 24 by 12 km each. The open sea is about 0.41 to 0.45 m in the sheets of the sea and slightly below 0 or without a height in others, so count everything below 0.46 m as sea.

### openstreetmap-pennsylvania-new-jersey-2026

- Two extracts from Geofabrik, as they were on 1 January 2026, because the square around Philadelphia reaches over the Delaware. A closed way comes as a line and as an area, so keep each number once per kind of shape. The square has about 572,000 building outlines, and 478,000 of them have a height. Few have `start_date`.
- The Schuylkill above the dam at Fairmount is a reservoir (`r8840964`) and not a river. League Island's basin belongs to the Delaware's one large area.
- The city's own data on OpenDataPhilly has building footprints with heights and property records with years. Their "City of Philadelphia License" reserves all rights in the database and has no grant to pass it on, so neither is used.

### acs-housing-age-2024

- Table B25034 of the American Community Survey, "Year Structure Built", in the table-based summary file: one text file for the whole country, with `|` between the columns. Block groups are the rows whose `GEO_ID` starts with `1500000US`. Their outlines are the cartographic boundary files of each state, in NAD83.
- It counts homes and not buildings, from a sample, and people often guess. Everything before 1940 is one period.

### usgs-3dep-13-philadelphia-2026

- Two tiles, `n41w076` and `n40w076`, on both sides of 40 degrees north. Rail yards, dams and motorway banks of today stand out in the bare ground.

### openstreetmap-latvia-2026

- The whole country from Geofabrik, as it was on 1 January 2026. Of the 186,644 buildings in and around Riga only 665 have a `start_date`, so the years come from the cadastre.
- The islands and arms of the Daugava are drawn as they are today. The reservoir above the dam is part of the river's area.

### lgia-dtm-20m

- One text file of `x y z` for the whole country in EPSG:10306 (LKS-2020), packed with 7-Zip. The archive holds one LZMA2 stream that starts at byte 32, which Python's `lzma` reads as a raw stream with the dictionary size from the archive's own header. The points come in columns from the west to the east, so reading can stop at the box's east edge.

### vzd-cadastre-riga-2026

- The map of Riga (`KKBuilding.shp`, one folder for each group of parcels) and the register of the whole country's buildings, one XML file for each municipality. They join on the cadastre number (`CODE` and `BuildingCadastreNr`). Both files change every week under the same address, so the stored files are the only copies of their day.
- The register has a year for most buildings (`BuildingExploitYear`, the first year of use). Many old houses have a round year such as 1900, and the medieval ones mostly the year of their last rebuilding.
- The map covers the municipality of Riga only. Jūrmala, Ķekava, Mārupe and Salaspils, which reach into the city's square, have files of their own that were not fetched.

### openstreetmap-oxfordshire-2026

- Geofabrik's extract of the county holds the whole square around Oxford. St Ebbes Street, St Clements Street and St Thomas Street have no apostrophe there, and the ring road is written `By-pass` in some places and `By-Pass` in others.
- A college is often dozens of small buildings, so `parts` in `content/oxford/landmarks.yaml` joins them.

### ea-lidar-composite-2022

- England's laser survey at 1 or 2 metres, bare ground (`lidar_composite_dtm`) and last return (`lidar_composite_last_return_dsm`, which sees through part of the leaves), under the Open Government Licence v3.0, one zip for each square of 5 km. Which squares exist is answered by a POST of a polygon to `https://environment.data.gov.uk/tiles/collections/survey/search`. `importers/ea_lidar.py` names squares from kilometres of the national grid, so another English city needs only its ranges.
- The zips are packed anew at each download, so their checksums differ though the heights inside are the same. The lock holds those of the first download. A square that answers 404 can be there a minute later: run the fetch again.
- The service that cuts out areas (WCS) answers 429 after a few requests.
- Between surveys of different years a new building can be missing. Lead roofs, water and glass often have no height.

### ign-bd-topo-marseille-2026

- IGN's vector service answers at most 5,000 buildings at a time, so ask in pages sorted by `cleabs`. A building on the edge of two pages can come twice.
- `date_d_apparition` is what an owner told the tax office. Before 1914 most years are round, and a third of the buildings have none. North of the Vieux-Port some houses of the 1950s have the years of the quarter that was blown up in 1943.
- Leave out greenhouses (`Serre`) and outbuildings (`Annexe`) by `nature` and `usage_1`. The heights are of the eaves.

### ign-rge-alti-marseille

- As `ign-rge-alti-paris`, every 10 metres. The sea has the height 0 or no data.

### openstreetmap-provence-2026

- Geofabrik's extract of Provence-Alpes-Côte d'Azur as it was on 1 January 2026. The sea is only the coastline, not an area. The buildings come from the cadastre and few have a year, so the houses are taken from BD TOPO.
