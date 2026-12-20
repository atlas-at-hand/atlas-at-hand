"""Itiner-e, the digital atlas of ancient roads: every road of the Roman Empire that its authors could place.

The site writes its whole data set anew each night as one file with a GeoJSON feature per line. There is no list of
versions and no checksum, so the stored file is the only copy of the night it was fetched. `read_segments` reads it as
delivered. Quirks are in .claude/skills/source-import/SKILL.md.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "itiner-e-2026"
FILE = "route-segments.ndjson"

DOWNLOADS = [Download(FILE, "https://itiner-e.org/route-segments/download", None)]

ROADS = ("Main Road", "Secondary Road")
# The sea lanes come from another group's simulation, and most rivers name no source.
OTHERS = ("Sea Lane", "River")
CERTAINTIES = ("Certain", "Conjectured", "Hypothetical")


@dataclass(frozen=True)
class Segment:
    """A road between two places or crossings. Years are as the source writes them: -312 is 312 BCE."""

    id: int
    name: str
    type: str
    certainty: str
    # None where the source says 0, which it uses for a date that nobody knows.
    start: int | None
    end: int | None
    # The road's own name, or the ancient list of stops that gives it.
    itinerary: str | None
    bibliography: str | None
    line: tuple[tuple[float, float], ...]


def read_segments(path: Path) -> Iterator[Segment]:
    """The roads of the file, without its sea lanes and rivers."""
    with path.open() as lines:
        for line in lines:
            if not line.strip():
                continue
            raw = json.loads(line)
            values, shape = raw["properties"], raw["geometry"]
            if values["type"] in OTHERS:
                continue
            if values["type"] not in ROADS or values["segmentCertainty"] not in CERTAINTIES:
                raise ValueError(f"road {raw['id']} is a {values['type']!r} that is {values['segmentCertainty']!r}")
            if shape["type"] != "LineString":
                raise ValueError(f"road {raw['id']} is a {shape['type']}")
            yield Segment(
                id=int(raw["id"]),
                name=_text(values["name"]) or "",
                type=values["type"],
                certainty=values["segmentCertainty"],
                start=_year(values["lowerDate"]),
                end=_year(values["upperDate"]),
                itinerary=_text(values["itinerary"]),
                bibliography=_text(values["bibliography"]),
                line=tuple((float(lon), float(lat)) for lon, lat, *_ in shape["coordinates"]),
            )


def _year(value: int | str | None) -> int | None:
    return int(value) or None if value not in (None, "") else None


def _text(value: str | None) -> str | None:
    return " ".join(value.split()) or None if value else None
