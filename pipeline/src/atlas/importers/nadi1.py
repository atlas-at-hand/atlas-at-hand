"""NADI-1 (Dalton et al. 2023): the extent of the North American ice sheets every 500 years from 25 to 1 ka.

Quirks are in the source-import skill.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np

from atlas.fetch import Download
from atlas.shapefile import polygons

SOURCE_ID = "nadi-1"
FILE = "NADI-1 shapefiles Dalton et al. QSR.zip"
DOWNLOADS = [Download(FILE, "https://zenodo.org/api/records/8161764/files/NADI-1%20shapefiles%20Dalton%20et%20al.%20QSR.zip/content",
                      "fde5b0c80e766183ba5ad87c611f3e56")]
# Ages in ka before 1950: 1 to 25 every 0.5.
AGES_KA = tuple(1 + i * 0.5 for i in range(49))
CRS = "EPSG:4326"


def _name(age_ka: float, kind: str) -> str:
    return f"NADI-1 shapefiles Dalton et al. QSR/{age_ka:g}ka_cal_{kind}_NADI-1_Dalton_etal_QSR"


def read(path: Path, age_ka: float, kind: str = "OPTIMAL") -> list[tuple[np.ndarray, ...]]:
    """The polygons of one slice in longitude and latitude: OPTIMAL, MIN or MAX."""
    with zipfile.ZipFile(path) as archive:
        name = _name(age_ka, kind)
        prj = archive.read(f"{name}.prj").decode()
        if 'GEOGCS["GCS_WGS_1984"' not in prj or "PROJCS" in prj:
            raise ValueError(f"{name}: expected WGS 84 longitude and latitude, not {prj[:80]}")
        return polygons(archive.read(f"{name}.shp"))
