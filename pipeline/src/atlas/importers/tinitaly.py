"""The bare ground of Rome, Venice, Naples, Pompeii, Florence, Syracuse, Siena, Milan, Genoa and Ravenna and around them, every 10 metres (TINITALY 1.1, Tarquini et al. 2023)."""

from __future__ import annotations

from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "tinitaly-1.1"
# Tiles of 50 km are named after their south-west corner in tens of kilometres and kilometres, and overlap by 50 m.
ROME = ("w46575", "w46580", "w46075", "w46080")
VENICE = ("w50070", "w50075", "w50570", "w50575")
NAPLES = ("w45090", "w45095")
FLORENCE = ("w48065", "w48565")
# East of 1,050 km the names begin with an e.
SYRACUSE = ("w41010", "e41005")
# The first of them is also Florence's.
SIENA = ("w48065", "w48070", "w47565", "w47570")
MILAN = ("w50050",)
GENOA = ("w49045", "w49050")
RAVENNA = ("w49070", "w49075")
TILES = ROME + VENICE + NAPLES + FLORENCE + SYRACUSE + SIENA[1:] + MILAN + GENOA + RAVENNA
DOWNLOADS = [Download(f"{t}_s10.zip", f"https://tinitaly.pi.ingv.it/data_1.1/{t}_s10/{t}_s10.zip", None) for t in TILES]
CRS = "EPSG:32632"
NODATA = -9999.0


def tile(path: Path, name: str) -> str:
    """What GDAL opens to read a tile inside its zip file."""
    stem = name.removesuffix(".zip")
    return f"/vsizip/{{{path}}}/{stem}/{stem}.tif"


def of(files: list, tiles: tuple[str, ...]) -> list:
    """The files of the lock that hold these tiles."""
    return [f for f in files if f.name.removesuffix("_s10.zip") in tiles]
