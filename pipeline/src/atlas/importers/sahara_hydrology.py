"""Dated traces of lakes, swamps and dry ground in the Sahara and the Sahel (Lézine et al. 2011).

Quirks are in the source-import skill.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "sahara-sahel-hydrology-2011"
FILE = "sahara-sahel2011hydro.txt"
DOWNLOADS = [Download(FILE, f"https://www.ncei.noaa.gov/pub/data/paleo/paleolimnology/africa/{FILE}", None)]
SAMPLES = 1436
PLACE = re.compile(r".{20,40}?\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+\S")
AGES = re.compile(r"(-?\d+)\s+(-?\d+)\s+(LY|L|P|F|A)\s*$")
LAKE = "L"


@dataclass(frozen=True)
class Sample:
    latitude: float
    longitude: float
    # Calibrated years before 1950.
    youngest: int
    oldest: int
    # L lake, LY playa, P swamp, F river terrace, A dry.
    status: str


def read(path: Path) -> list[Sample]:
    # Not splitlines, which also breaks at a byte inside some sample names.
    lines = path.read_text("latin-1").split("\n")
    first = next(n for n, line in enumerate(lines) if line.startswith("SiteName"))
    last = next(n for n, line in enumerate(lines) if line.startswith("2a."))
    samples = []
    # The header takes two lines.
    for line in filter(str.strip, lines[first + 2 : last]):
        place, ages = PLACE.match(line), AGES.search(line)
        if place is None or ages is None:
            raise ValueError(f"cannot read {line!r}")
        samples.append(Sample(float(place[1]), float(place[2]), *sorted((int(ages[1]), int(ages[2]))), ages[3]))
    if len(samples) != SAMPLES:
        raise ValueError(f"expected {SAMPLES} samples, not {len(samples)}")
    return samples
