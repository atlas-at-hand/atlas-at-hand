"""Viabundus 2.1, the land roads and waterways of northern Europe between 1350 and 1650.

One GeoJSON file of lines. Quirks are in .claude/skills/source-import/SKILL.md.
"""

from __future__ import annotations

import json
from pathlib import Path

from atlas.fetch import Download
from atlas.importers.itinere import Segment

SOURCE_ID = "viabundus-2.1"
FILE = "Viabundus-2.1-edges.geojson"
DOWNLOADS = [Download(FILE, f"https://zenodo.org/api/records/25012263/files/{FILE}/content", "dd5275391c0eab8d0b6bc293690a5706")]

LAND = ("land", "winter")


# The source's words for its classes of certainty: "very certain", "mediocre", where the line is "more or less at the
# location" of the road, and uncertain, which the site draws dashed.
CERTAINTY = {1: "Certain", 2: "Conjectured", 3: "Hypothetical"}


def read_land_roads(path: Path) -> list[list[tuple[float, float]]]:
    """The lines of the roads on land."""
    return [[(x, y) for x, y, *_ in segment.line] for segment in read_segments(path)]


def read_segments(path: Path) -> list[Segment]:
    """The roads on land. The source draws roads between larger towns from afar, which stands in for main roads."""
    out = []
    for feature in json.loads(path.read_text())["features"]:
        values = feature["properties"]
        if values["type"] in LAND:
            out.append(Segment(
                id=values["id"], name="", type="Main Road" if values["zoomlevel"] == 1 else "Secondary Road",
                certainty=CERTAINTY[values["certainty"]], start=values["fromyear"], end=values["toyear"], itinerary=None,
                bibliography=None, line=tuple(map(tuple, feature["geometry"]["coordinates"]))))
    return out
