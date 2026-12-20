"""The bare ground around New Orleans every third of a second of arc, about 10 metres (USGS 3D Elevation Program, seamless
1/3 arc-second DEM). Tiles of one degree are named after their north-west corner, in NAD83 longitude and latitude, with
heights in metres above NAVD88. The city's square crosses 30 degrees north and 90 degrees west, so it needs four tiles.
Much of the city lies below the sea, down to about 3 metres under it."""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "usgs-3dep-13-new-orleans-2026"
CRS = "EPSG:4269"
STEP = 10
TILES = ("n30w091", "n30w090", "n31w091", "n31w090")
DOWNLOADS = [Download(f"USGS_13_{t}.tif", f"https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{t}/USGS_13_{t}.tif", None) for t in TILES]
