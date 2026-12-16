"""How much of Europe had trees from 75,000 to 15,000 years ago, from pollen (Kern et al. 2025).

Quirks are in the source-import skill.
"""

from __future__ import annotations

import csv
from pathlib import Path

from atlas.fetch import Download
from atlas.importers.legacy_vegetation import Sample

SOURCE_ID = "glacial-europe-pollen-2025"
FILE = "REV_aggregated_Kern.csv"
DOWNLOADS = [Download(FILE, f"https://download.pangaea.de/dataset/973049/files/{FILE}", None)]


def read(path: Path) -> list[Sample]:
    with path.open(encoding="utf-8", newline="") as file:
        return [Sample(row["site_name"], float(row["lat"]), float(row["long"]), float(row["age [yrs cal BP]"]) / 1000, float(row["Total trees [%]"]))
                for row in csv.DictReader(file) if "NA" not in (row["age [yrs cal BP]"], row["Total trees [%]"])]
