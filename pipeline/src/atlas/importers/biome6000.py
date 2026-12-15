"""The vegetation around pollen samples, today, 6,000 and 21,000 years ago (BIOME 6000).

Quirks are in the source-import skill.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "biome-6000-1"
FILE = "BIOME 6000 DB classified plotfile_v1.csv"
DOWNLOADS = [Download(FILE, "https://researchdata.reading.ac.uk/99/1/BIOME%206000%20DB%20classified%20plotfile_v1.csv", None)]


@dataclass(frozen=True)
class Site:
    age_ka: int
    latitude: float
    longitude: float
    biome: str


def read(path: Path) -> list[Site]:
    # Lines end in a lone carriage return.
    text = path.read_text("latin-1").replace("\r\n", "\n").replace("\r", "\n")
    return [Site(int(row["Target age (ka)"]), float(row["Latitude"]), float(row["Longitude"]), row["Biome 6000 Consolidated Name"])
            for row in csv.DictReader(io.StringIO(text)) if row["Latitude"].strip() and row["Longitude"].strip()]
