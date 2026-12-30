"""The bare ground of Finland every 10 metres (Korkeusmalli 10 m) of the National Land Survey of Finland, by the sheets of Ostrobothnia.

FUNET, the network of Finland's universities, keeps the sheets of 2019 open to all. Heights are metres in N2000 on ETRS-TM35FIN
(EPSG:3067). The sea lies at 0 or a little below it, and there is no height outside Finland.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling

from atlas.fetch import Download

SOURCE_ID = "nls-finland-dem-10m-2019"
CRS = "EPSG:3067"
# Metres of a cell.
STEP = 10
MIRROR = "https://www.nic.funet.fi/index/geodata/mml/dem10m/2019"
SHEETS = tuple("""
N3242 N3244 N3421 N3422 N3423 N3424 N3441 N3442 N3443 N3444 P3114 P3123 P3124 P3131 P3132 P3133 P3134 P3141 P3142 P3143
P3144 P3213 P3214 P3223 P3231 P3232 P3233 P3234 P3241 P3242 P3243 P3244 P3311 P3312 P3313 P3314 P3321 P3322 P3323 P3324
P3331 P3332 P3333 P3334 P3341 P3342 P3343 P3344 P3411 P3412 P3413 P3414 P3421 P3422 P3423 P3424 P3431 P3432 P3433 P3434
P3441 P3442 P3443 P3444 P4122 P4211 P4212 P4221 P4222 Q3131 Q3133 Q3134 Q3311 Q3312 Q3313 Q3314 Q3323 Q3324 Q3331 Q3332
Q3333 Q3334 Q3341 Q3342 Q3343 Q3344 Q3431 Q3433 Q4111 Q4112 Q4121 Q4122 Q4211 R4113 R4131 R4132 R4133 R4134 R4141 R4142
R4143 R4144 R4231 R4232 R4233 R4234 R4241 R4242 R4243 R4244 R4311 R4312 R4313 R4314 R4321 R4322 R4323 R4324 R4331 R4332
R4341 R4342 R4411 R4412 R4413 R4414 R4421 R4422 R4423 R4424 R4431 R4432 R4441 R4442 S4131 S4132 S4133 S4134 S4311 S4312
S4313 S4331
""".split())
DOWNLOADS = [Download(f"{sheet}.tif", f"{MIRROR}/{sheet[:2]}/{sheet[:3]}/{sheet}.tif", None) for sheet in SHEETS]


def coarse(path: Path, by: int) -> tuple[np.ndarray, rasterio.Affine]:
    """One sheet with the mean height of every `by` cells, and NaN where there is none."""
    with rasterio.open(path) as sheet:
        heights = sheet.read(1, out_shape=(sheet.height // by, sheet.width // by), masked=True, resampling=Resampling.average)
        return heights.filled(np.nan).astype(np.float32), sheet.transform @ rasterio.Affine.scale(by)
