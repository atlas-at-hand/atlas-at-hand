"""DATED-1 (Hughes et al. 2015): the extent of the Eurasian ice sheets every 1,000 years from 25 to 10 ka.

Quirks are in the source-import skill.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np

from atlas.fetch import Download
from atlas.shapefile import polygons

SOURCE_ID = "dated-1"
FILE, README = "DATED-1_TimeSlices_shp.zip", "DATED-1_readme.pdf"
_STORE = "https://store.pangaea.de/Publications/HughesA-etal_2015/"
# PANGAEA publishes no checksums.
DOWNLOADS = [Download(FILE, _STORE + FILE, None), Download(README, _STORE + README, None)]
AGES_KA = tuple(float(age) for age in range(10, 26))
# North Pole Lambert Azimuthal Equal Area on WGS 84 (the readme), as every .prj gives it.
CRS = "+proj=laea +lat_0=90 +lon_0=0 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs"


def read(path: Path, age_ka: float, kind: str = "mc") -> list[tuple[np.ndarray, ...]]:
    """The polygons of one slice in metres of CRS: mc (most credible), min or max."""
    with zipfile.ZipFile(path) as archive:
        name = f"DATED1 TimeSlices shp/TS{age_ka:g}_{kind}"
        prj = archive.read(f"{name}.prj").decode()
        if "North_Pole_Lambert_Azimuthal_Equal_Area" not in prj or 'PARAMETER["Central_Meridian",0.0]' not in prj:
            raise ValueError(f"{name}: expected the North Pole Lambert projection, not {prj[:80]}")
        return polygons(archive.read(f"{name}.shp"))
