"""How much of Europe and Asia had trees over the last 14,000 years, from pollen (LegacyVegetation, Herzschuh et al. 2025).

Quirks are in the source-import skill.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "legacy-vegetation-1"
EUROPE, ASIA = "2025_Europe.csv", "2025_Asia.csv"
DOWNLOADS = [Download(EUROPE, f"https://download.pangaea.de/dataset/963611/files/{EUROPE}", None),
             Download(ASIA, f"https://download.pangaea.de/dataset/963610/files/{ASIA}", None)]


@dataclass(frozen=True)
class Sample:
    site: str
    latitude: float
    longitude: float
    # Thousands of years before 1950.
    age_ka: float
    # The share of the land around the site that had trees, from 0 to 1.
    trees: float


def read(path: Path) -> list[Sample]:
    with path.open(encoding="utf-8", newline="") as file:
        rows = csv.reader(file)
        names = next(rows)
        site, latitude, longitude, age, trees = (names.index(name) for name in (
            "Dataset_ID", "Latitude", "Longitude", "Age_mean [yrs BP]", "forest [mean of cover in %]"))
        return [Sample(row[site], float(row[latitude]), float(row[longitude]), float(row[age]) / 1000, float(row[trees]) / 100)
                for row in rows if row[age] not in ("", "NA") and row[trees] not in ("", "NA")]
