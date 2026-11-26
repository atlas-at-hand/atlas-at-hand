# Global Geographic History Atlas

Product and engineering specification.

## 1. Product scope

Build a free, public, multilingual map of how Earth's physical geography changed from 20,000 BCE to today. Cover all continents, oceans, and both poles in the first public release. Combine global reconstructions with finer regional evidence wherever available. Include human activity where it changed physical geography, such as dam construction, river diversion, and land reclamation.

Users can choose a place and date, see the best available reconstruction, and inspect the evidence behind it. The atlas shows where coverage is missing and where sources disagree. Detail varies across regions, dates, and layers.

## 2. Map layers

| Layer | Features and requirements |
| --- | --- |
| Terrain and seafloor | Dated land elevation, seafloor depth, and relief. Use modern terrain as a reference where the reconstruction method supports it. Keep ice-surface elevation distinct from the terrain beneath it. |
| Coastlines and sea level | Land and ocean extent, islands, straits, land bridges, and submerged shelves. Derive shorelines from geographically varying relative sea level and reconstructed terrain. Compare with dated coastal evidence where available. |
| Ice and glaciers | Grounded ice sheets, floating ice shelves, mountain glaciers, and their retreat or advance. Show ice extent and thickness where supported, with distinct symbols for grounded and floating ice. |
| Rivers and inland water | Rivers, drainage basins, lakes, wetlands, and deltas. Derive candidate drainage from terrain and check it against mapped former channels, lake levels, and regional evidence. Preserve documented closed basins and ice-dammed lakes. |
| Biomes and land cover | Reconstructed vegetation regions and documented land-cover changes. Show the underlying observations and the uncertainty of boundaries where available. |
| Landscape change | Documented uplift or subsidence, erosion, sediment deposition, eruptions, landslides, and other landform changes. Include mapped human changes such as reservoirs, canals, and reclaimed coastlines when evidence supports their extent and dates. |

## 3. Map and timeline

- Provide a 3D globe, a flat map, and a searchable text view. Keep the chosen date and layers when moving to another region. Search by physical feature name or coordinates.
- Let users jump to a date, step through available snapshots, toggle layers, and compare two dates at the same location in synchronized views. Display the effective date of each layer when the selected date falls between source snapshots.
- At 20,000 BCE and other dates between native snapshots, show the nearest supported reconstruction with its actual date, or show a derived estimate with its method. Apply interpolation only where the method is documented and appropriate to the layer. Preserve discrete changes and gaps.
- Make each feature or raster sample inspectable. Show its source, date or date range, evidence type, spatial resolution, and available uncertainty. Show alternate reconstructions where the evidence supports more than one interpretation.
- Provide shareable links that preserve location, dates, layers, and release version. Include attribution in embeds and exports. Public exploration works without an account.

## 4. Sources and reconstruction

Use PMIP4 ICE-6G_C and GLAC-1D as candidate global reconstructions, GEBCO for modern terrain and bathymetry, GAPSLIP for relative sea-level observations, and NOAA paleoclimate archives for lake-level and environmental records. Add published regional geological surveys and dated observations for independent checks and finer detail. Review each source's geographic and temporal coverage, methods, and licence before import.

Preserve native time slices, grid spacing, horizontal coordinate systems, and elevation reference surfaces. Harmonize datums before combining layers. Derive shoreline, terrain, and ice overlays from consistent inputs for each reconstruction. When regional data are used, document where the regional method applies, how it meets the global baseline, and how disagreements are handled.

Show mapped observations, published reconstructions, and atlas-derived estimates with distinct legends. Record unknown uncertainty explicitly. Publish coverage by layer, region, and period so users can distinguish an unmapped area from a documented absence. Keep displayed precision consistent with the evidence.

## 5. Data and software

| Component | Specification |
| --- | --- |
| Data model | Stable IDs for features, versions, sources, and alternative reconstructions. Each record stores its date or interval, original chronology, evidence type, method, source and licence, spatial resolution, uncertainty, and release version. Keep the date the feature describes separate from the date the record changed. |
| Chronology | Use astronomical years internally and BCE/CE in the interface. Preserve model time coordinates and original age units. Convert calibrated years before present only when the source defines its reference epoch. Retain uncalibrated radiocarbon ages in their original form until calibration. |
| Preparation | Use QGIS for visual inspection. Use Python with xarray, GDAL, PROJ, and GeoPandas/Shapely for repeatable imports, coordinate alignment, and geometry validation. Use GRASS GIS for drainage modelling. |
| Storage | Use PostgreSQL/PostGIS for dated vector features, spatial indexes, and provenance. Store gridded series in Zarr or NetCDF and raster snapshots in Cloud Optimized GeoTIFF. Keep immutable source and release assets in object storage. |
| Frontend and delivery | Use TypeScript, React, and CesiumJS. Serve tiled imagery, vector overlays, and quantized-mesh terrain through a CDN, including the poles. Load data by viewport, zoom, and date. Keep map state independent of the renderer. |
| Data access | Provide a documented feature API, GeoJSON and GeoParquet exports where licences permit, and a catalogue for raster assets. Document BCE-capable time queries and preserve original source metadata. |
| Release pipeline | Version inputs and transformations. Validate dates, geometry, coverage, and citations before publication. Switch tiles, feature data, and metadata together through an atomic release manifest with rollback. Use Docker and CI for reproducibility, pytest for data checks, Playwright for browser tests, and k6 for load testing. |
