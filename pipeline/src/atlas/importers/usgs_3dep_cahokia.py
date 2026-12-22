"""The bare ground around Cahokia and St. Louis every third of a second of arc, about 10 metres (USGS 3D Elevation Program,
seamless 1/3 arc-second DEM). Tiles of one degree are named after their north-west corner, in NAD83 longitude and
latitude, with heights in metres above NAVD88. The square crosses 90 degrees west, and the mounds that stand today show in
the grid."""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "usgs-3dep-13-cahokia-2026"
CRS = "EPSG:4269"
STEP = 10
TILES = ("n39w091", "n39w090")
DOWNLOADS = [Download(f"USGS_13_{t}.tif", f"https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{t}/USGS_13_{t}.tif", None) for t in TILES]
