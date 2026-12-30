"""How many buildings each census section of Barcelona has from each decade, from the city's own open data.

The city counts the buildings of the cadastre by the year of their construction, for each of its 1,068 census sections, and
publishes the outlines of the sections. Everything before 1901 is one group, and the four decades to 1940 are another.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

import shapely

from atlas.fetch import Download

SOURCE_ID = "open-data-bcn-buildings-2026"
COUNTS, SECTIONS = "2026_edificacions_any_con.csv", "BarcelonaCiutat_SeccionsCensals.json"
_DATASET = "https://opendata-ajuntament.barcelona.cat/data/dataset"
DOWNLOADS = [
    Download(COUNTS, f"{_DATASET}/99af646a-ee11-471e-9bed-7ddcde7147fc/resource/06fe9b47-0940-47a7-96b2-93904624b158/download/{COUNTS}", None),
    Download(SECTIONS, f"{_DATASET}/808daafa-d9ce-48c0-925a-fa5afdb1ed41/resource/db90a207-d125-4f80-aac5-f9d5d6e648f5/download", None),
]
# The first group is everything before 1901.
PERIODS = ("<1901", "1901-1940", "1941-1950", "1951-1960", "1961-1970", "1971-1980", "1981-1990", "1991-2000", "2001-2010", "2011-2020", "2021-2030")


@dataclass
class Section:
    """A census section in longitude and latitude, and its number of buildings from each of PERIODS."""

    shape: shapely.Geometry
    counts: list[int] = field(default_factory=lambda: [0] * len(PERIODS))


def read(counts: Path, sections: Path) -> list[Section]:
    found = {(int(s["codi_districte"]), int(s["codi_seccio_censal"])): Section(shapely.from_wkt(s["geometria_wgs84"])) for s in json.loads(sections.read_text(encoding="utf-8"))}
    with counts.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            found[int(row["Codi_districte"]), int(row["Seccio_censal"])].counts[PERIODS.index(row["Any_construccio"])] += int(row["Nombre"])
    return list(found.values())
