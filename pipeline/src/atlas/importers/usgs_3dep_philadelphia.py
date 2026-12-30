"""The bare ground around Philadelphia every third of a second of arc, about 10 metres (USGS 3D Elevation Program, seamless
1/3 arc-second DEM). Tiles of one degree are named after their north-west corner, in NAD83 longitude and latitude, with
heights in metres above NAVD88. The city lies on the line between two of them, at 40 degrees north."""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "usgs-3dep-13-philadelphia-2026"
CRS = "EPSG:4269"
STEP = 10
TILES = ("n41w076", "n40w076")
DOWNLOADS = [Download(f"USGS_13_{t}.tif", f"https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{t}/USGS_13_{t}.tif", None) for t in TILES]
