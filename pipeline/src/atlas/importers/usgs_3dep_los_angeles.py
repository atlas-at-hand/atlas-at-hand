"""The bare ground around Los Angeles every third of a second of arc, about 10 metres (USGS 3D Elevation Program,
seamless 1/3 arc-second DEM). Tiles of one degree are named after their north-west corner, in NAD83 longitude and
latitude, with heights in metres above NAVD88. The city's square crosses the 34th parallel south of downtown, so it
needs two of them."""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "usgs-3dep-13-los-angeles-2026"
CRS = "EPSG:4269"
STEP = 10
TILES = ("n35w119", "n34w119")
DOWNLOADS = [Download(f"USGS_13_{t}.tif", f"https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{t}/USGS_13_{t}.tif", None) for t in TILES]
