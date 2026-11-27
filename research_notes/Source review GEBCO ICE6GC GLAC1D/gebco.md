# GEBCO global bathymetry and topography grid (GEBCO_2026) source review

Review date: 2026-11-26. Release reviewed: GEBCO_2026 Grid.

How to read the citations. "PDF documentation" means `GEBCO_Grid_docmentation.pdf` (the file name has that misspelling). "Terms PDF" means `GEBCO_Grid_terms_of_use.pdf`. Both ship inside every GEBCO_2026 download zip. I extracted them from the TID netCDF zip (https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1). The BODC README says every zip holds "terms of use and documentation" (https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/00readme.txt). "netCDF header" means the output of `ncdump -h`, run against the archived file through HTTP byte-range reads, for example https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc. "GeoTIFF metadata" means `gdalinfo` run on an archived tile through `/vsicurl/`. The file headers are provider-written metadata, so they count as primary sources. They are cited separately from the prose documentation because the two sometimes disagree.

## Release name, DOI, download URLs, formats and grid variants

### Takeaway
GEBCO_2026 is the latest release. Its DOI is 10.5285/4f68d5c7-45eb-f999-e063-7086abc036fa, and it was published in April 2026. It comes in two elevation variants, "ice surface elevation" and "sub-ice topo/bathy", plus a Type Identifier (TID) grid. Each one is offered as a global netCDF file or as 8 GeoTIFF or Esri ASCII tiles of 90° x 90°.

### Cited findings
- The gridded data page calls the release "GEBCO's current gridded bathymetric data set, the GEBCO_2026 Grid." Source: [gebco.net gridded bathymetry data](https://www.gebco.net/data-products/gridded-bathymetry-data).
- How I confirmed it is the latest. The CEDA archive directory `bodc/gebco/global` lists gebco_2014, then gebco_2019 to gebco_2026, plus gebco_one_minute_2008. It has no folder newer than gebco_2026. Source: [CEDA archive listing](https://data.ceda.ac.uk/bodc/gebco/global). The errata page also treats GEBCO_2026 as the latest release. Source: [GEBCO errata](https://www.gebco.net/data-products/gridded-bathymetry-data/data-set-errata).
- DOI: `10.5285/4f68d5c7-45eb-f999-e063-7086abc036fa`. It resolves to the BODC Published Data Library record https://www.bodc.ac.uk/data/published_data_library/catalogue/10.5285/4f68d5c7-45eb-f999-e063-7086abc036fa. Sources: [gebco.net gridded bathymetry data](https://www.gebco.net/data-products/gridded-bathymetry-data), [BODC README](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/00readme.txt).
- Release dates. The PDF documentation says "The GEBCO_2026 Grid was released in April 2026." The netCDF header gives `date_created = "2026-04-17"`. The CEDA catalogue gives a publication date of 23 April 2026. The GEBCO news item is dated 27 April 2026. Sources: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1), [netCDF header](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc), [CEDA catalogue](https://catalogue.ceda.ac.uk/uuid/fb236c93aa574cb9b5154db45dfdd784/), [GEBCO news](https://www.gebco.net/news/release-gebco2026-grid).
- Formats. The global files come in netCDF. Tiles come as "a set of 8 tiles (each with an area of 90° x 90°)" in Esri ASCII raster and "Data GeoTIFF". The download app at https://download.gebco.net gives user-defined subsets in netCDF, Esri ASCII raster and Data GeoTIFF. The data are also served over OPeNDAP. Sources: [gebco.net gridded bathymetry data](https://www.gebco.net/data-products/gridded-bathymetry-data), [GEBCO news](https://www.gebco.net/news/release-gebco2026-grid).
- Variants. The PDF documentation says: "The GEBCO_2026 grid is made available in two versions, containing: land and ice surface elevation information; under-ice topography information for Greenland and Antarctica." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- Ice-surface elevation downloads, with zip sizes as listed on gebco.net. Source: [gebco.net gridded bathymetry data](https://www.gebco.net/data-products/gridded-bathymetry-data).
  - netCDF: https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.zip?download=1 is 4 GB zipped and 7.0 GB unzipped.
  - GeoTIFF: https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/geotiff/gebco_2026_geotiff.zip?download=1 is 4 GB zipped and 7.2 GB unzipped.
  - Esri ASCII: https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/esri_ascii_raster/gebco_2026_ascii.zip?download=1 is 4.8 GB zipped and 18.2 GB unzipped.
- Sub-ice topo/bathy downloads. Source: [gebco.net gridded bathymetry data](https://www.gebco.net/data-products/gridded-bathymetry-data).
  - netCDF: https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/sub_ice_topography_bathymetry/netcdf/GEBCO_2026_sub_ice.zip?download=1 is 4.1 GB zipped and 7.0 GB unzipped.
  - GeoTIFF: https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/sub_ice_topography_bathymetry/geotiff/gebco_2026_sub_ice_topo_geotiff.zip?download=1 is 4.1 GB zipped and 7.2 GB unzipped.
  - Esri ASCII: https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/sub_ice_topography_bathymetry/esri_ascii_raster/gebco_2026_sub_ice_ascii.zip?download=1 is 4.9 GB zipped and 18.2 GB unzipped.
- TID grid downloads. Source: [gebco.net gridded bathymetry data](https://www.gebco.net/data-products/gridded-bathymetry-data).
  - netCDF: https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1 is 94.4 MB zipped and 3.5 GB unzipped.
  - GeoTIFF: https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/geotiff/gebco_2026_tid_geotiff.zip?download=1
  - Esri ASCII: https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/esri_ascii_raster/gebco_2026_tid_ascii.zip?download=1
- Unzipped files are also available individually on CEDA, with MD5 checksums. Source: CEDA JSON directory listings such as [ice_surface_elevation/netcdf](https://data.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf).
  - Ice-surface netCDF: `GEBCO_2026.nc`, 7,466,018,396 bytes, md5 7d24e99113651f5278b50e99bb9e92f9.
  - Sub-ice netCDF: `GEBCO_2026_sub_ice.nc`, 7,466,018,396 bytes, md5 e517925b1b3601f9608bae71661ec5e4.
  - TID netCDF: `gebco_2026_tid.nc`, 3,733,523,740 bytes. Inside the zip the same file is named `GEBCO_2026_TID.nc`.
  - Ice-surface GeoTIFF tiles are named like `gebco_2026_n90.0_s0.0_w-180.0_e-90.0_geotiff.tif` and are about 933 MB each. Sub-ice tiles are `gebco_2026_sub_ice_n.._s.._w.._e.._geotiff.tif`. TID tiles are `gebco_2026_tid_n.._geotiff.tif`. Esri ASCII tiles are `gebco_2026_n.._s.._w.._e.._ascii.asc`, each with a `.asc.aux.xml` sidecar.
- Polar stereographic companion grids are also offered. They are IBCAO in EPSG:3996 and IBCSO in EPSG:9354 on a 500 m grid. Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).

### Inferences
- The atlas should pin the import to the CEDA file paths and MD5s above, not to the download app, because the app produces subsets on request.
- Both elevation variants are needed for paleogeography. The sub-ice grid supports rebound and ice-removal calculations, and the ice-surface grid serves the modern display.

### Gaps
- Unknown whether the BODC landing page states extra fields beyond the CEDA record. A WebFetch of the BODC Published Data Library page returned only generic navigation, so the BODC landing page content could not be checked. The CEDA catalogue record and the README stand in for it.

## Citation text GEBCO asks users to use

### Takeaway
Two citation forms are in circulation. The BODC README, gebco.net and the CEDA record use the long form, "GEBCO Bathymetric Compilation Group 2026 (2026). The GEBCO_2026 Grid ...". The PDF documentation's attribution section uses a short form, "GEBCO Compilation Group (2026) GEBCO 2026 Grid (doi: ...)". Both carry the same DOI.

### Cited findings
- The BODC README in the archive says "The citation for these data should read: GEBCO Bathymetric Compilation Group 2026 (2026). The GEBCO_2026 Grid - a continuous terrain model for oceans and land at 15 arc-second intervals. NERC EDS British Oceanographic Data Centre NOC. doi:10.5285/4f68d5c7-45eb-f999-e063-7086abc036fa". Source: [BODC README](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/00readme.txt).
- The gebco.net page gives the same form: "GEBCO Bathymetric Compilation Group 2026 (2026). The GEBCO_2026 Grid - a continuous terrain model for oceans and land at 15 arc-second intervals. doi:10.5285/4f68d5c7-45eb-f999-e063-7086abc036fa". Source: [gebco.net gridded bathymetry data](https://www.gebco.net/data-products/gridded-bathymetry-data).
- The CEDA catalogue lists the author as "GEBCO Bathymetric Compilation Group 2026", the year as 2026 and the publisher as NERC British Oceanographic Data Centre. Source: [CEDA catalogue](https://catalogue.ceda.ac.uk/uuid/fb236c93aa574cb9b5154db45dfdd784/).
- PDF documentation, section 6.0 "Data set attribution": "If the data sets are used in a presentation or publication then we ask that you acknowledge the source. This should be of the form: GEBCO_2026 Grid. GEBCO Compilation Group (2026) GEBCO 2026 Grid (doi: 10.5285/4f68d5c7-45eb-f999-e063-7086abc036fa)". Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- The CEDA licence README adds: "When using these data you must cite them correctly using the citation given on the catalogue record." Source: [CEDA licence README](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/00README_catalogue_and_licence.txt).
- The polar grids have their own attribution forms in the PDF, for IBCAO v4.0 and IBCSO v2. These are listed only for the GEBCO_2022 polar grids. Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).

### Inferences
- The long form is the safer choice for the source record. The DOI catalogue record and the archive README both use it, and the CEDA licence README requires the catalogue citation.

### Gaps
- None for the global grid. The PDF gives no GEBCO_2026-specific attribution for the IBCAO 5.2 or IBCSO polar products.

## Licence and terms of use

### Takeaway
GEBCO says the grid "is placed in the public domain and may be used free of charge". Users may copy, redistribute, adapt and commercially exploit it, provided they attribute it, do not imply official status or endorsement, do not misrepresent it, and do not use it for navigation. The CEDA archive copy separately lists the UK Open Government Licence v3. That conflict is unresolved in the documentation.

### Cited findings
- Terms page URL: https://www.gebco.net/data-products/gridded-bathymetry/terms-of-use. Its text matches section 7 of the PDF documentation and the Terms PDF. Sources: [GEBCO terms of use](https://www.gebco.net/data-products/gridded-bathymetry/terms-of-use), [Terms PDF](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- Key terms, quoted from the Terms PDF and PDF documentation section 7.2. Source: [Terms PDF](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
  - "The GEBCO Grid is placed in the public domain and may be used free of charge."
  - "Use of the GEBCO Grid indicates that the user accepts the conditions of use and disclaimer information given below."
  - "Users are free to: Copy, publish, distribute and transmit The GEBCO Grid; Adapt The GEBCO Grid; Commercially exploit The GEBCO Grid, by, for example, combining it with other information, or by including it in their own product or application"
  - "Users must: Acknowledge the source of The GEBCO Grid. A suitable form of attribution is given in the documentation that accompanies The GEBCO Grid. Not use The GEBCO Grid in a way that suggests any official status or that GEBCO, or the IHO or IOC, endorses any particular application of The GEBCO Grid. Not mislead others or misrepresent The GEBCO Grid or its source."
- Scope of the terms: "These terms of use apply to The GEBCO Grid and other GEBCO-derived information products", and "'The GEBCO Grid' ... should be interpreted as meaning The GEBCO Grid and other GEBCO-derived information products". Source: [Terms PDF](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- Disclaimer quotes. Source: [Terms PDF](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
  - "The GEBCO Grid should NOT be used for navigation or for any other purpose involving safety at sea."
  - "The GEBCO Grid is made available 'as is'. ... the accuracy and completeness of The GEBCO Grid cannot be guaranteed."
- The netCDF global attribute `license` reads "The GEBCO Grid is placed in the public domain and may be used free of charge. Use of the GEBCO Grid indicates that the user accepts the conditions of use and disclaimer information: https://www.gebco.net/". Source: [netCDF header](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc).
- Conflict. The CEDA archive README says "Use of these data is covered by the following licence(s): http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/". The CEDA catalogue record shows the same OGL v3 URL, with permitted use listed as "Any". Sources: [CEDA licence README](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/00README_catalogue_and_licence.txt), [CEDA catalogue](https://catalogue.ceda.ac.uk/uuid/fb236c93aa574cb9b5154db45dfdd784/).

### Inferences
- Derived products such as GeoJSON or GeoParquet contours and coastlines, raster or vector tiles, and paleo-shifted terrain fall under "Adapt" and "Copy, publish, distribute and transmit". The terms extend to "GEBCO-derived information products", so the same attribution and no-endorsement conditions carry into atlas outputs. Format conversion and re-export are not restricted anywhere in the terms.
- Practical reading of the licence. "Public domain" from GEBCO plus attribution conditions is not a CC0-style waiver. Treat it as "public domain with conditions". The OGL v3 listing at CEDA also permits reuse with attribution. My reading of OGL v3 comes from general knowledge of that licence, not a fetched copy. Under either reading, the atlas's planned uses look permitted if it attributes GEBCO, adds a not-for-navigation note and makes no endorsement claim. The source record should list both licence statements.
- The atlas legend and exports should carry the GEBCO citation and the "not for navigation" line.

### Gaps
- Unknown which licence governs when the two disagree. GEBCO and BODC documents do not explain why CEDA lists OGL v3 while gebco.net says public domain.
- The terms page shows no last-updated date. The Terms PDF in the zip has a file date of 2026-04-07.

## Spatial and temporal coverage

### Takeaway
Coverage is global, land plus ocean, from 90°S to 90°N and 180°W to 180°E. Cell centres run from ±89°59'52.5" in latitude and ±179°59'52.5" in longitude. The grid is a modern snapshot of compiled bathymetry and terrain published April 2026. No single epoch is stated, and the source data span many survey dates.

### Cited findings
- PDF documentation section 4.0: "GEBCO's global gridded data sets provide coverage, spanning 89° 59' 52.5''N, 179° 59' 52.5''W to 89° 59' 52.5''S, 179° 59' 52.5''E on a 15 arc-second geographic latitude and longitude grid." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- netCDF header: `geospatial_bounds = -180., -90., 180., 90.` and `geospatial_vertical_min = -10930.`, `geospatial_vertical_max = 8627.` metres. Source: [netCDF header](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc).
- The CEDA catalogue lists a temporal range of "1 June 2025 00:00:00 to 1 April 2026 23:59:59" and a latest data update of 1 April 2026. Source: [CEDA catalogue](https://catalogue.ceda.ac.uk/uuid/fb236c93aa574cb9b5154db45dfdd784/).
- The GEBCO_2026 page gives no time period for the source data, only "The grid was published in April 2026." Source: [GEBCO_2026 grid page](https://www.gebco.net/data-products-gridded-bathymetry-data/gebco2026-grid).
- The news release says "28.7% of the world's ocean floor has now been mapped to modern standards", up from 27.3% for GEBCO_2025. Source: [GEBCO news](https://www.gebco.net/news/release-gebco2026-grid).

### Inferences
- The CEDA temporal range probably describes the compilation window for this release, not the dates of the measurements. Source surveys and the land DEMs (SRTM era, GMTED2010, BedMachine) span decades. For the atlas, record the temporal reference as "present day, compiled 2025-06 to 2026-04, published 2026-04" and keep it as the 0 BP / modern baseline.

### Gaps
- Unknown which reference epoch the topography represents. The documentation does not state one, and the CEDA range is not explained.

## Grid spacing, dimensions and cell registration

### Takeaway
The grid is 15 arc-second, 1/240°, 43,200 rows by 86,400 columns, and pixel-centre (cell-centre) registered. The documentation says this in plain words, and the file metadata agrees.

### Cited findings
- PDF documentation section 2.1: "It provides global coverage of elevation data, in meters, on a 15 arc-second interval geographic grid and consists of 43200 rows x 86400 columns, giving 3,732,480,000 data points. The data values are pixel-centre registered i.e. they refer to elevations, in meters, at the centre of grid cells." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1). The same wording is on the [GEBCO_2026 grid page](https://www.gebco.net/data-products-gridded-bathymetry-data/gebco2026-grid).
- netCDF header facts. Source: [netCDF header](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc).
  - Dimensions are `lon = 86400 ; lat = 43200`.
  - The resolution attributes are `geospatial_lat_resolution = 0.00416666666666667` and `geospatial_lon_resolution = 0.00416666666666667`.
  - `node_offset = 1.`
- The coordinate values are cell centres. `lat` runs from -89.9979166666667 to 89.9979166666667, and `lon` runs from -179.997916666667 to 179.997916666667. These are half a cell, 0.00208333°, inside the edges. Source: `ncdump -v lat,lon` on [GEBCO_2026.nc](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc).
- GeoTIFF tiles are 21600 x 21600 pixels with origin (-180, 90), pixel size 0.004166666666667, and `AREA_OR_POINT=Area`. Source: GeoTIFF metadata of [gebco_2026_n90.0_s0.0_w-180.0_e-90.0_geotiff.tif](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/geotiff/gebco_2026_n90.0_s0.0_w-180.0_e-90.0_geotiff.tif).
- The Esri ASCII header uses corner registration keywords: `xllcorner -180.000000000000`, `yllcorner -90.000000000000`, `cellsize 0.004166666667`. Source: header of [gebco_2026_n0.0_s-90.0_w-180.0_e-90.0_ascii.asc](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/esri_ascii_raster/gebco_2026_n0.0_s-90.0_w-180.0_e-90.0_ascii.asc).

### Inferences
- `node_offset = 1` is the GMT convention for pixel registration, so it agrees with the prose. Cell edges fall on exact multiples of 15″ from -180/-90, and the global grid has no duplicated antimeridian column.

### Gaps
- None.

## Horizontal CRS and vertical reference

### Takeaway
The horizontal CRS is geographic WGS 84, EPSG:4326. The documentation says only that the grid "can be assumed to be relative to WGS84". Heights are relative to mean sea level, with no named vertical datum. GEBCO says some shallow-water sources use other vertical datums. The netCDF header's vertical CRS attribute, EPSG:5831, conflicts with the prose.

### Cited findings
- PDF documentation section 4.0: "The GEBCO grid can be assumed to be relative to WGS84." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- PDF documentation section 4.0: "GEBCO's global elevation models are generated by the assimilation of heterogeneous data types, assuming all of them to be referred to Mean Sea Level. However, in some shallow water areas, the grid includes data from sources having a vertical datum other than mean sea level." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- netCDF header facts. Source: [netCDF header](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc).
  - The `crs` variable has `grid_mapping_name = "latitude_longitude"`, `epsg_code = "EPSG:4326"`, `semi_major_axis = 6378137.` and `inverse_flattening = 298.257223563`.
  - The global attributes include `geospatial_bounds_crs = "WGS84"` and `geospatial_bounds_vertical_crs = "EPSG:5831"`.
  - `elevation:standard_name = "height_above_mean_sea_level"`.
- I checked with the local PROJ database. `projinfo EPSG:5831` resolves to `VERTCRS["Instantaneous Water Level depth"`, a depth system that is positive down. Source: local PROJ database, run 2026-11-26.
- The GeoTIFF tiles carry EPSG:4326, `ID["EPSG",4326]`. Source: GeoTIFF metadata of [ice-surface tile](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/geotiff/gebco_2026_n90.0_s0.0_w-180.0_e-90.0_geotiff.tif).
- The TID netCDF `crs` WKT is `GEOGCS["unknown",DATUM["unnamed",SPHEROID["Spheroid",6378137,298.257223563]]...` and has no EPSG code. Source: header of [gebco_2026_tid.nc](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.nc).
- The Great Lakes erratum for GEBCO_2026 reports a "difference in vertical datum across some source datasets" that causes discontinuities. Source: [GEBCO errata](https://www.gebco.net/data-products/gridded-bathymetry-data/data-set-errata).

### Inferences
- Record the vertical reference as "mean sea level, no specific vertical datum; mixed datums in some shallow areas". Do not adopt EPSG:5831. It describes instantaneous-water-level depth, which contradicts both `geospatial_vertical_positive = "up"` and the MSL prose. It looks like a metadata error. EPSG:4326 is the right horizontal code.
- The decimetre-to-metre differences between MSL realisations are far below the grid's quality for paleoshoreline work, but the atlas should not claim a geodetic vertical datum. The datum-harmonization skill should treat GEBCO as "MSL, unspecified".

### Gaps
- Unknown which WGS 84 realisation is meant. The documentation says only "WGS84".

## netCDF variables, units, data type, sign convention and the TID grid

### Takeaway
The elevation file has `elevation(lat, lon)` as int16 metres, positive up, so ocean depths are negative. It also has `lat` and `lon` as float64 and a `crs` variable. The TID file holds `tid(lat, lon)` as int8 with 21 codes and fill value 127.

### Cited findings
- Elevation netCDF variables. Source: [netCDF header](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc).
  - `short elevation(lat, lon)` has `standard_name = "height_above_mean_sea_level"`, `long_name = "Elevation relative to sea level"`, `units = "m"` and `grid_mapping = "crs"`.
  - `double lat(lat)` is `degrees_north` and `double lon(lon)` is `degrees_east`.
  - `char crs` holds the CRS.
  - The global attributes include `Conventions = "CF-1.6, ACDD-1.3"`.
- The elevation variable in the netCDF header has no `_FillValue` attribute. Source: [netCDF header](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc).
- The sub-ice netCDF header is identical to the ice-surface header, apart from the netCDF dataset name. It has the same `title`, `summary` and variable names. Source: diff of `ncdump -h` output for [GEBCO_2026_sub_ice.nc](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/sub_ice_topography_bathymetry/netcdf/GEBCO_2026_sub_ice.nc) against GEBCO_2026.nc.
- PDF documentation section 5.1: "the data are stored as a two-dimensional array of 2-byte integer values of elevation in metres, with negative values for bathymetric depths and positive values for topographic heights. GEBCO's TID grids are provided in the same NetCDF format, but data are stored as a two-dimensional array of single byte integers." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- TID netCDF variable. `byte tid(lat, lon)` has `long_name = "GEBCO Type Identifier"`, `_FillValue = 127b` and `flag_values = 0, 10, 11, 12, 13, 14, 15, 16, 17, 40, 41, 42, 43, 44, 45, 46, 47, 48, 70, 71, 72`. Source: header of [gebco_2026_tid.nc](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.nc).
- PDF documentation section 3.0: the TID grid "identifies the type of source data that the corresponding grid cells in the GEBCO Grid are based on". Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1). Its Table 2 defines the codes:
  - 0 is land.
  - Direct measurements:
    - 10 single beam.
    - 11 multibeam.
    - 12 seismic.
    - 13 isolated sounding.
    - 14 ENC sounding.
    - 15 lidar.
    - 16 optical light sensor.
    - 17 combination of direct methods.
  - Indirect measurements:
    - 40 is "Predicted based on satellite-derived gravity data".
    - 41 is "Interpolated based on a computer algorithm".
    - 42 is digital contours from charts.
    - 43 is contours from ENCs.
    - 44 is "bathymetric depths from multiple sources including measured and derived data ... where interpolation between sounding points is guided by satellite-derived gravity data".
    - 45 is predicted from helicopter or flight-derived gravity.
    - 46 is grounded-iceberg draft from satellite freeboard.
    - 47 is grounded Argo float data.
    - 48 is animal-borne data loggers.
  - Unknown:
    - 70 is "Pre-generated grid ... based on mixed source data types".
    - 71 is unknown source.
    - 72 is "Steering points - depth value used to constrain the grid in areas of poor data coverage".
- The GeoTIFF elevation band is `Type=Int16`, `NoData Value=-32767`, `Unit Type: m`. The Esri ASCII elevation tiles have `NODATA_value -32767`, and the TID ASCII tiles have `NODATA_value 127`. Sources: GeoTIFF metadata of [ice-surface tile](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/geotiff/gebco_2026_n90.0_s0.0_w-180.0_e-90.0_geotiff.tif), ASCII headers of [elevation tile](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/esri_ascii_raster/gebco_2026_n0.0_s-90.0_w-180.0_e-90.0_ascii.asc) and [TID tile](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/esri_ascii_raster/gebco_2026_tid_n0.0_s-90.0_w-180.0_e-90.0_ascii.asc).

### Inferences
- The TID codes map onto evidence classes. 10 to 17 are measured, 40 to 48 are indirect or modelled, and 70 to 72 are unknown or mixed. 0 is land, where the TID says nothing about land DEM quality. This suits the uncertainty-display skill's evidence classes.
- Only one TID grid is published. It appears to describe the bathymetric source of each cell, not the ice surface. See the polar section for sampled evidence.

### Gaps
- Unknown whether any elevation cell carries the -32767 nodata value. The documentation describes a continuous global grid and does not say.

## Antarctica and Greenland in each variant, and polar sources

### Takeaway
The ice-surface variant carries the ice-sheet and ice-shelf surface. The sub-ice variant replaces it with bed topography and sub-ice-shelf bathymetry for Greenland and Antarctica only. Both come from BedMachine Greenland v6 and BedMachine Antarctica v3. The polar ocean comes from complete regional grids, IBCAO v5.2 north of about 64°N and IBCSO south of 50°S, feather-blended into the global grid.

### Cited findings
- PDF documentation section 2.1: "The information for ice-surface elevation and under-ice topography/bathymetry is taken from IceBridge BedMachine Greenland, Version 6 (Morlighem, M. et al. 2025) and data based on MEaSUREs BedMachine Antarctica, Version 3 (Morlighem, M. 2022)." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- PDF documentation, land data: "South of 60°S, the land/ ice-surface elevation topography is largely determined from MEaSUREs BedMachine Antarctica, Version 3 ... For areas north of 60°N, land data are largely taken from IceBridge BedMachine Greenland, Version 6 ...; Svalbard Archipelago: Terrengmodell Svalbard (S0 Terrengmodell) ...; Global Multi-resolution Terrain Elevation Data 2010 (GMTED2010) ...; Global Self-consistent, Hierarchical, High-resolution Geography Database (GSHHG)". Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- Arctic: "Arctic Ocean region (approx. north of 64°N). The data for this region are taken from version 5.2 of the International Bathymetric Chart of the Arctic Ocean (IBCAO) and included as a regional compilation in the GEBCO_2026 Grid." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- Southern Ocean: "Southern Ocean region (south of 50°S). This data set is included as a regional compilation in the GEBCO_2026 Grid ... on a 500m interval grid ... developed at the Alfred Wegener Institute (AWI)". The paragraph links to IBCSO. Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- Polar blending: "For the polar regions, complete grids were provided due to the complexities of incorporating data held in polar coordinates", and "these data sets were included using feather blending techniques from Global Mapper software version 26.2". Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- Older and newer documentation differ. GEBCO_2025 used BedMachine Greenland v5, BedMachine Antarctica v2, IBCAO 5.1 and SRTM15+ v2.7. North of 60°N it took land "largely" from GMTED2010. GEBCO_2026 moves to BedMachine Greenland v6 and Antarctica v3, IBCAO 5.2, SRTM15+ v2.8, and adds GSHHG. Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1), sections 2.1 and 2.2.
- I sampled values at single cells from the archived GeoTIFF tiles with `gdallocationinfo` on 2026-11-26. This is my own check, not a documentation statement. Source: [CEDA GEBCO_2026 tiles](https://data.ceda.ac.uk/bodc/gebco/global/gebco_2026).

  | Location (lon, lat) | Ice-surface (m) | Sub-ice (m) | TID |
  |---|---|---|---|
  | Ross Ice Shelf (-175, -81) | 39 | -657 | 45 |
  | Ronne-Filchner Ice Shelf (-60, -77) | 41 | -671 | 41 |
  | East Antarctic interior (106, -75) | 3281 | 221 | 70 |
  | Greenland interior (-40, 72) | 3104 | -85 | 0 |
  | Nordaustlandet, Svalbard (25, 79.8) | 680 | 678 | 0 |
  | Open ocean (0, 0) | -4936 | -4936 | 11 |

### Inferences
- The ice-surface variant shows floating ice-shelf surfaces as positive land-like elevations, about 40 m on the Ross and Ronne shelves. The sub-ice variant shows the seafloor beneath them. A modern land and ocean mask cut at 0 m from the ice-surface grid would therefore class ice shelves as land. The atlas needs a separate ice mask, for example BedMachine's mask, to separate grounded ice from floating ice.
- The TID at ice-shelf cells (45, airborne gravity) describes the sub-shelf bathymetry, so the single TID grid tracks the seafloor or bed source.
- Outside Greenland and Antarctica the two variants appear to match, apart from a 2 m difference at the Svalbard sample. The documentation does not explain that difference, and one sample cannot settle it.
- For paleogeography, use the sub-ice grid plus BedMachine ice thickness as the bed for rebound and ice-removal calculations. Do not use the sub-ice grid as a picture of a deglaciated landscape, because it carries no isostatic rebound.

### Gaps
- Unknown which IBCSO version GEBCO_2026 uses. The 2026 section of the PDF does not number it. The website reference list cites IBCSO v2 and IBCAO v4.0, but the body text does not tie them to this release.
- Unknown how ice shelves, ice rises and the grounding line are treated. The documentation does not mention floating ice explicitly.
- Unknown whether ice caps outside Greenland and Antarctica (Svalbard, Canadian Arctic, Patagonia, Alaska) have sub-ice beds. The documentation limits the sub-ice version to Greenland and Antarctica.
- The PDF's Southern Ocean paragraph says "Version 2.7 of SRTM15_plus is used in some regions as a 'base grid'", while the global base is v2.8. This may describe IBCSO's internal base. The text does not say.

## Compilation method

### Takeaway
GEBCO_2026 starts from SRTM15+ v2.8, which merges land topography with measured and gravity-predicted bathymetry. SRTM15+ v2.8 uses a SWOT-derived gravity field and machine learning. GEBCO adds sparse regional multibeam-based grids from the four Seabed 2030 Regional Centers by remove-restore blending between about 50°S and 60°N, and feather-blends complete polar grids in.

### Cited findings
- "The grid uses as a 'base' Version 2.8 of the SRTM15+ data set [Tozer et al 2019] largely between latitudes of 50° South and 60° North. This data set is a fusion of land topography with measured and estimated seafloor topography - predictions based on satellite-derived gravity data." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- "This release of the SRTM15+ data set uses a new highly-accurate gravity field data set from the Surface Water and Ocean Topography (SWOT) satellite (Yu et al., 2024) and machine learning methods to produce a bathymetric model (Sandwell et al., 2025)." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- "The Regional Centers have compiled gridded bathymetric data sets, largely based on multibeam data ... For areas outside of the polar regions (primarily south of 60°N and north of 50°S), these data sets are in the form of 'sparse grids', i.e. only grid cells that contain data were populated." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- The remove-restore method: "a two-stage process of computing the difference between the new data and the 'base' grid and then gridding the difference and adding the difference back to the existing 'base' grid. The aim is to achieve a smooth transition between the 'new' and 'base' data sets with the minimum of perturbation of the existing base data set." The PDF cites Smith and Sandwell 1997, Becker, Sandwell and Smith 2009, and Hell and Jakobsson 2011. Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- The four Regional Centers are listed in the PDF. Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
  - Southern Ocean, at AWI.
  - Pacific Ocean, at Earth Sciences New Zealand.
  - Atlantic and Indian Oceans, at LDEO, Columbia University.
  - Arctic and North Pacific Oceans, at Stockholm University and CCOM/UNH.
  - The Global Center is at BODC/NOC in the UK.
- "Some additional edits were made to the final grid to remove erroneous values identified in the previous grid releases." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- The land data outside polar regions "are taken directly from SRT15+ V2.8". The "SRT15+" spelling is in the original. Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- Draft grids go through review by the Seabed 2030 and GEBCO technical and regional mapping committees before release. Source: [GEBCO grid development](https://www.gebco.net/data-products/gridded-bathymetry-data/grid-development).
- Older and newer docs disagree on release timing. The grid-development page says releases come "generally in June each year". GEBCO_2026 came out in April 2026 and GEBCO_2025 in July 2025. Sources: [GEBCO grid development](https://www.gebco.net/data-products/gridded-bathymetry-data/grid-development), [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).

### Inferences
- Values can change between releases outside measured areas because of blending. The PDF notes this for 2021 to 2022. The atlas should pin one release and never mix tiles from different releases.

### Gaps
- No per-dataset changelog for 2026. The page points to the data contributors list, which I did not review: https://www.gebco.net/about-us/acknowledgements/our-data-contributors.

## Published uncertainty and accuracy

### Takeaway
GEBCO publishes no per-cell uncertainty grid and no quantitative accuracy figure. The TID grid, which records source type, is the only per-cell quality layer. Accuracy statements are qualitative disclaimers.

### Cited findings
- Only two companion products are published for GEBCO_2026, the elevation variants and the TID grid. No uncertainty layer is listed. Sources: [gebco.net gridded bathymetry data](https://www.gebco.net/data-products/gridded-bathymetry-data), [BODC README](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/00readme.txt).
- "the accuracy and completeness of The GEBCO Grid cannot be guaranteed", "The GEBCO Grid is based on bathymetric data from many different sources of varying quality and coverage", and "the resolution of The GEBCO Grid may be significantly different to that of the resolution of the underlying measured data." Source: [Terms PDF](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- "While every effort is made to produce an error free grid, some artefacts may still appear in the data set." Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1), section 8.0.
- The grid-development page and the CEDA record give no vertical or horizontal error statistics. Sources: [GEBCO grid development](https://www.gebco.net/data-products/gridded-bathymetry-data/grid-development), [CEDA catalogue](https://catalogue.ceda.ac.uk/uuid/fb236c93aa574cb9b5154db45dfdd784/).
- `geospatial_vertical_resolution = 1.`, in metres, describes integer storage, not accuracy. Source: [netCDF header](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc).

### Inferences
- The atlas has to derive any uncertainty itself, for example a class-based uncertainty keyed on TID, or uncertainty from BedMachine's own error fields in polar areas. It should label the result as atlas-derived, not GEBCO-published.

### Gaps
- No quantitative accuracy figure exists in the primary documentation. The error properties of SRTM15+ v2.8 are in its own documentation (https://topex.ucsd.edu/WWW_html/srtm15_plus.html), which this review did not cover.

## Import gotchas

### Takeaway
The main traps are these. The files are large, about 7.5 GB per netCDF. netCDF latitude runs south to north while GeoTIFF is north-up. Nodata differs by format: no fill attribute on netCDF elevation, -32767 in GeoTIFF and ASCII, 127 for TID. The vertical-CRS metadata is wrong. The TID flag_meanings string is malformed. The sub-ice file is indistinguishable from the ice-surface file by metadata. Four open errata exist.

### Cited findings
- Sizes. `GEBCO_2026.nc` and `GEBCO_2026_sub_ice.nc` are 7,466,018,396 bytes each. `gebco_2026_tid.nc` is 3,733,523,740 bytes. Each GeoTIFF tile is about 933 MB. The Esri ASCII sets are 18.2 GB unzipped. Sources: [CEDA listing](https://data.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf), [gebco.net gridded bathymetry data](https://www.gebco.net/data-products/gridded-bathymetry-data).
- The longitude convention is -180 to 180, with centres from -179.997917 to 179.997917. Latitude in the netCDF ascends from -89.997917 to 89.997917, so row 0 is the southernmost. The TID netCDF also ascends. Source: `ncdump -v lat,lon` on [GEBCO_2026.nc](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc) and [gebco_2026_tid.nc](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.nc).
- GeoTIFF tiles are north-up, with origin (-180, 90) and negative y pixel size. Source: GeoTIFF metadata of [ice-surface tile](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/geotiff/gebco_2026_n90.0_s0.0_w-180.0_e-90.0_geotiff.tif).
- The TID netCDF's `crs:GeoTransform` attribute reads `"-180 0.0041666666666666666 0 90 0 -0.0041666666666666666 "`. That describes a north-up layout, while the file's `lat` array ascends. Source: header of [gebco_2026_tid.nc](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.nc).
- Nodata. The netCDF elevation has no `_FillValue`. GeoTIFF and ASCII elevation use -32767. TID uses `_FillValue = 127b` and ASCII `NODATA_value 127`. Sources: netCDF headers and tile headers cited in the variables section.
- The vertical CRS attribute is `geospatial_bounds_vertical_crs = "EPSG:5831"`, which is "Instantaneous Water Level depth". It conflicts with `geospatial_vertical_positive = "up"`. Sources: [netCDF header](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc), local `projinfo EPSG:5831`.
- The TID `flag_meanings` attribute has 19 space-separated tokens for 21 `flag_values`. One token runs two names together, "iceberg_groundinggrounded_Argo_float_derived", and no token covers code 48. Source: header of [gebco_2026_tid.nc](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.nc).
- The sub-ice and ice-surface netCDF headers are identical, with the same title and summary. Only the file name tells them apart. Source: header diff of [GEBCO_2026_sub_ice.nc](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/sub_ice_topography_bathymetry/netcdf/GEBCO_2026_sub_ice.nc) and GEBCO_2026.nc.
- File names inside the zips differ in case from the CEDA loose files. For example, `GEBCO_2026_TID.nc` is inside the zip and `gebco_2026_tid.nc` is on CEDA. The documentation PDF inside the zip is spelled `GEBCO_Grid_docmentation.pdf`. Source: `unzip -l` of [gebco_2026_tid.zip](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1).
- Open GEBCO_2026 errata. Source: [GEBCO errata](https://www.gebco.net/data-products/gridded-bathymetry-data/data-set-errata).
  - North Pacific off the NW coast of the USA, about 10°N to 64°N: "An offset in depth values has been identified between the 2025 and 2026 releases", from a processing error in one source dataset. A correction is planned for a future release.
  - Great Lakes: vertical datum differences between source datasets cause discontinuities.
  - Lake Union, Seattle: "erroneous data ... indicating a depth of -2217 metres" where nearby values are about 30 m.
  - Off Hyuga, Japan, at 32.3312 N, 131.8187 E: erroneous data on the continental shelf.
- An older erratum may persist. GEBCO_2024 had Arctic "line artifacts pointing toward the North Pole" north of about 70°N, marked "under investigation". It is not listed under 2026. Source: [GEBCO errata](https://www.gebco.net/data-products/gridded-bathymetry-data/data-set-errata).
- GEBCO describes the grid as CF-1.6-compliant netCDF-4. Source: [PDF documentation](https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026/type_identifier_grid/netcdf/gebco_2026_tid.zip?download=1), section 5.1.

### Inferences
- Import code should read coordinates from the `lat` and `lon` arrays, not assume an orientation. It should flip rows when writing north-up COGs and set nodata explicitly on output. The parser should name the variant from the file name and record its MD5.
- Hard-code the TID code table from PDF Table 2 rather than parsing `flag_meanings`.
- The 2025 to 2026 North Pacific offset and the Lake Union spike fall in coastal areas the atlas renders. Mask or flag them, or check them against GEBCO_2025 for that region.

### Gaps
- Unknown whether netCDF elevation contains any -32767 cells, and how a reader without a `_FillValue` attribute should treat them. The documentation does not say.
- I found no documentation on GEBCO's netCDF chunking or compression settings. These affect partial-read performance.
