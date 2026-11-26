---
name: source-import
description: Checklist for reviewing and importing a data source. Use when evaluating a new dataset, writing or changing an import script, or adding a source record.
---

# Source import

Source rules: `docs/spec.md` sections 4 and 5. Import keeps the data in its **native** form. Reprojection, resampling, datum shifts and blending happen later in derivation steps that write new assets (see the `datum-harmonization` skill).

## Steps

1. **Review the source before writing code.** Fill in the source record:
   - name, version, DOI or URL, and the citation text the source asks for
   - licence, plus whether redistribution, derived products, and GeoJSON/GeoParquet exports are permitted
   - spatial coverage and temporal coverage
   - native time slices and their units, grid spacing, and cell registration (centre or corner)
   - horizontal CRS and vertical reference surface
   - method summary and published uncertainty

   Write `unknown` with a one-line reason for any field the documentation does not state. If the licence is unclear or forbids redistribution, stop and ask the user before importing. When reviewing several sources at once, use the `anthropic-skills:deep-research` skill.

   Done when every field holds a value or an explained `unknown`.

2. **Store the original unchanged.** Upload the downloaded files to object storage under a path keyed by SHA-256. Record the URL, retrieval date, checksum and version. Treat the original as immutable. A new upstream version becomes a new source record.

3. **Read the data as delivered.** Open NetCDF with `decode_times=False` (the `chronology` skill covers time conversion). Use GDAL or rasterio for rasters and GeoPandas for vectors. Keep the longitude convention, latitude order, nodata value and units the source uses, and write them to the metadata.

4. **Attach provenance to every record.** Each record gets the data model fields from spec section 5: stable ID, valid date or interval, original chronology, evidence type, method, source and licence, spatial resolution, uncertainty, and release version.

5. **Validate.** Write pytest checks for:
   - CRS present, matching the source record
   - coordinate ranges consistent with the stated convention (0 to 360 or -180 to 180)
   - nodata values detected and masked
   - time coordinates monotonic and matching the documented slices
   - vector geometries valid under Shapely. When `make_valid` repairs a geometry, store a flag on the record.

   Done when the checks pass on the full source, not a sample.

## Per-source notes

Add a heading here for each source once it has been reviewed. Note the quirks that its documentation does not make obvious, such as which variable holds bedrock versus ice surface, or a time axis counted in ka.
