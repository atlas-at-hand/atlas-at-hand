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

## Per-source notes

Add a heading here for each source once it has been reviewed. Note the quirks that its documentation does not make obvious. The full review of the first three sources, with citations, is `reports/Source review GEBCO ICE6GC GLAC1D.md`.

None of the providers publishes SHA-256 sums. Compute SHA-256 at download and check it against the provider's md5 where one exists.

### gebco-2026

- Two elevation files with identical headers, `GEBCO_2026.nc` (ice surface) and `GEBCO_2026_sub_ice.nc` (bed under Greenland and Antarctic ice). Only the file name tells them apart.
- Ice shelves read about +40 m in the ice-surface file, so a 0 m cut marks them as land. Use the sub-ice file and an ice mask.
- `elevation` has no `_FillValue`. GeoTIFF and ASCII tiles use -32767. TID uses 127, and its `flag_meanings` string is malformed, so take the code table from the PDF documentation.
- Ignore the vertical CRS attribute EPSG:5831 and the TID file's `GeoTransform`. Read the coordinate arrays.

### ice-6g_c-vm5a-pmip4-10min and ice-6g_c-vm5a-1deg

- The age is only in the file name and a string attribute, never a time axis.
- Only the 1-degree files have ice thickness (`stgit`). The 10-minute files spell surface altitude `Orog`, the 1-degree files `orog`.
- `Topo` is the seafloor under ice shelves. `Topo_Diff` is not `Topo(t) - Topo(0)` under ice, so compute the delta from `Topo` directly.
- In the 10-minute files `sftlf` equals `Topo > 0` in every cell, so the provider land mask is the contemporaneous shoreline.
- Coordinates are float32. Take grid steps from the grid size (360/n, 180/n), not from coordinate differences. `atlas.surface.to_north_up` places longitude values as cell west edges and latitude values as cell centres.
- The Peltier site's TLS chain fails verification and publishes no checksums. `atlas.importers.ice6g_c_1deg` downloads Wayback Machine captures of the provider URLs, pinned by capture timestamp. The Wayback Machine refuses bursts of parallel requests, so rerun `atlas fetch` until every file is in the lock. Each run resumes.
- GEBCO's netCDF files open in GDAL with the `netcdf:<path>:elevation` driver prefix, which gives a north-up grid. Opened without the prefix, GDAL picks the HDF5 driver and returns no georeferencing. The file's origin is 89.99999999999999, not 90.

### glac-1d-pmip4

- All 261 slices are in one 812 MB file of doubles. Read one slice at a time.
- No variable has a units attribute, and the time axis needs units set by hand.
- `HDC` is the ice-shelf top and `HDCB` the shelf base. There is no seafloor under shelves and no bedrock variable.
- `ICEM` is a fraction, so the importer needs a threshold. Ice thickness `HGLOBH` is in a separate file on a 0.5 by 0.25 degree grid with longitudes from 180.25 to 539.75.
