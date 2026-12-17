"""The latitudes of the biomes at pollen sites in northern Africa today and 6,000 years ago (Harrison and Prentice 2018).

The atlas uses it as a check on the green Sahara. Quirks are in the source-import skill.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "north-africa-biome-latitudes-2018"
BASE = "https://researchdata.reading.ac.uk/176"
THEN, NOW = "biomes_used_6ka.csv", "biomes_used_0ka.csv"
FILES = (THEN, NOW, "precipitation.csv", "README_N_Africa_diag.docx")
DOWNLOADS = [Download(name, f"{BASE}/{n}/{name}", None) for n, name in zip((1, 2, 4, 5), FILES)]
BIOMES = ("savanna", "xerophytic", "steppe", "desert")


def read(path: Path) -> list[tuple[float, str]]:
    """Latitude and biome of each site, as lowercase names of BIOMES. A latitude can have several."""
    rows = list(csv.reader(io.StringIO(path.read_text("utf-8-sig"))))
    # The header of today's file has "Savannah " with a space.
    header = [name.strip().lower().replace("savannah", "savanna") for name in rows[0]]
    if header != ["latitude", *BIOMES]:
        raise ValueError(f"unexpected columns {rows[0]}")
    return [(float(row[0]), biome) for row in rows[1:] if row and row[0] for biome, mark in zip(BIOMES, row[1:]) if mark.strip() == "1"]
