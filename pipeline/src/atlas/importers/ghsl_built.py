"""How much of each hectare around Istanbul was built on, every five years since 1975 (GHS-BUILT-S R2023A)."""

from __future__ import annotations

from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "ghs-built-s-r2023a"
EPOCHS = tuple(range(1975, 2021, 5))
# The tile of 1,000 by 900 km that holds Istanbul.
TILE = "R5_C21"
_BASE = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A"


def _set(epoch: int) -> str:
    return f"GHS_BUILT_S_E{epoch}_GLOBE_R2023A_54009_100"


def name(epoch: int) -> str:
    return f"{_set(epoch)}_V1_0_{TILE}.zip"


DOWNLOADS = [Download(name(e), f"{_BASE}/{_set(e)}/V1-0/tiles/{name(e)}", None) for e in EPOCHS]
CRS = "ESRI:54009"
NODATA = 65535


def raster(path: Path, epoch: int) -> str:
    """What GDAL opens to read an epoch inside its zip file. Values are square metres of buildings per cell."""
    return f"/vsizip/{{{path}}}/{name(epoch).removesuffix('.zip')}.tif"
