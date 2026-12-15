"""Plant cover, lakes and wetlands of northern Africa and Arabia 6,000 years ago (Hoelzmann et al. 1998).

Quirks are in the source-import skill.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from atlas.fetch import Download

SOURCE_ID = "african-6k-land-surface-1998"
FILE = "sah_6k.txt"
DOWNLOADS = [Download(FILE, f"https://www.ncei.noaa.gov/pub/data/paleo/pollen/africa6k/{FILE}", None)]
HEADER = ["RECN", "LATI", "LONG", "SEA_", "LAKE", "WETL", "PDD_", "STEPPE", "SAVANNA", "XERO", "TDFO", "TMEF"]
COVERS = ("steppe", "savanna", "dry woods and scrub", "tropical deciduous forest", "tropical mountain forest")
CELLS = 1431


@dataclass(frozen=True)
class Africa6k:
    """One row per cell of one degree that is not all sea."""

    # Of the cell's centre.
    latitude: np.ndarray
    longitude: np.ndarray
    # The share of the cell under lakes, 0 to 1.
    lake: np.ndarray
    # The share of its land under each of COVERS. The shares of a cell sum to 1, or to 0 where it is all lake.
    cover: np.ndarray


def read(path: Path) -> Africa6k:
    header, *lines = [line.split() for line in path.read_text("latin-1").splitlines() if line.strip()]
    if header != HEADER or len(lines) != CELLS:
        raise ValueError(f"expected {CELLS} cells with the columns {HEADER}")
    # Numbers have decimal commas.
    values = np.array([[float(value.replace(",", ".")) for value in line[1:]] for line in lines])
    cover = values[:, 6:]
    return Africa6k(values[:, 0], values[:, 1], values[:, 3], cover / np.maximum(cover.sum(axis=1, keepdims=True), 1e-9))
