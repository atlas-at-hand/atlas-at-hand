"""Viabundus 2.1, the land roads and waterways of northern Europe between 1350 and 1650.

One GeoJSON file of lines. Quirks are in .claude/skills/source-import/SKILL.md.
"""

from __future__ import annotations

import json
from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "viabundus-2.1"
FILE = "Viabundus-2.1-edges.geojson"
DOWNLOADS = [Download(FILE, f"https://zenodo.org/api/records/25012263/files/{FILE}/content", "dd5275391c0eab8d0b6bc293690a5706")]

LAND = ("land", "winter")


def read_land_roads(path: Path) -> list[list[tuple[float, float]]]:
    """The lines of the roads on land."""
    features = json.loads(path.read_text())["features"]
    return [f["geometry"]["coordinates"] for f in features if f["properties"]["type"] in LAND]
