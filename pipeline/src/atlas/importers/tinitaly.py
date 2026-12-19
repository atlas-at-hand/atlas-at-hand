"""The bare ground of Rome and Naples and around, every 10 metres (TINITALY 1.1, Tarquini et al. 2023)."""

from __future__ import annotations

from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "tinitaly-1.1"
# Tiles are named after their south-west corner in tens of kilometres and kilometres, and overlap by 50 m.
ROME = ("w46575", "w46580", "w46075", "w46080")
NAPLES = ("w45090", "w45095")
TILES = ROME + NAPLES
DOWNLOADS = [Download(f"{t}_s10.zip", f"https://tinitaly.pi.ingv.it/data_1.1/{t}_s10/{t}_s10.zip", None) for t in TILES]
CRS = "EPSG:32632"
NODATA = -9999.0


def tile(path: Path, name: str) -> str:
    """What GDAL opens to read a tile inside its zip file."""
    stem = name.removesuffix(".zip")
    return f"/vsizip/{{{path}}}/{stem}/{stem}.tif"
