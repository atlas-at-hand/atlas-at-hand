"""The latitude of the Sahara's southern edge in West Africa over time (Collins et al. 2013).

Quirks are in the source-import skill.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "sahara-sahel-boundary-2013"
FILE = "Collins_2013_Sahara-Sahel_boundary.tab"
DOWNLOADS = [Download(FILE, "https://doi.pangaea.de/10.1594/PANGAEA.820485?format=textfile", None)]
ROWS = 219
# Where the paper puts the edge today, and what its dust is compared with.
TODAY = 19


@dataclass(frozen=True)
class Edge:
    age_ka: float
    latitude: float


def read(path: Path) -> list[Edge]:
    table = path.read_text("utf-8").split("*/\n", 1)[1].splitlines()
    if not table[0].startswith("Age [ka BP]\tLatitude north"):
        raise ValueError(f"unexpected columns {table[0]!r}")
    edges = [Edge(float(age), float(latitude)) for age, latitude, *_ in (line.split("\t") for line in table[1:])]
    if len(edges) != ROWS:
        raise ValueError(f"expected {ROWS} rows, not {len(edges)}")
    return edges
