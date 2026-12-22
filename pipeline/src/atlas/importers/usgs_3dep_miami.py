"""The bare ground around Miami every third of a second of arc, about 10 metres (USGS 3D Elevation Program, seamless 1/3
arc-second DEM). The tile of one degree is named after its north-west corner, in NAD83 longitude and latitude, with
heights in metres above NAVD88. The city's square lies inside one tile."""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "usgs-3dep-13-miami-2026"
CRS = "EPSG:4269"
STEP = 10
FILE = "USGS_13_n26w081.tif"
DOWNLOADS = [Download(FILE, f"https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/n26w081/{FILE}", None)]
