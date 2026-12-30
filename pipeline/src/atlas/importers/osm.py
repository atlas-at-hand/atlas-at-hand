"""Reads buildings, water, streets, green land and walls from an extract of OpenStreetMap.

The extracts of 1 January are the ones Geofabrik keeps for years. Each has a module of its own (osm_rome.py).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import osmium
import osmium.io
import shapely
from shapely.geometry.base import BaseGeometry

# Tags that decide whether the atlas reads a feature.
KEYS = ("building", "building:part", "natural", "waterway", "landuse", "leisure", "highway", "railway",
        "barrier", "historic", "bridge", "aeroway", "wikidata", "man_made", "place", "tourism", "amenity")


@dataclass(frozen=True)
class Feature:
    # "w123" for a way, "r123" for a relation.
    id: str
    tags: dict[str, str]
    # Longitude and latitude. A closed way can come twice, as a line and as an area.
    shape: BaseGeometry


def read(path: Path, box: tuple[float, float, float, float], keys: tuple[str, ...] = KEYS) -> Iterator[Feature]:
    """Every line and area with one of the keys that touches a box of west, south, east and north."""
    window = shapely.box(*box)
    shapes = osmium.geom.WKBFactory()
    stream = (osmium.FileProcessor(osmium.io.File(str(path), "pbf"))
              .with_areas(osmium.filter.KeyFilter(*keys))
              .with_filter(osmium.filter.EmptyTagFilter())
              .with_filter(osmium.filter.KeyFilter(*keys)))
    for thing in stream:
        if thing.is_node() or thing.is_relation():
            continue
        try:
            if thing.is_area():
                shape = shapely.from_wkb(shapes.create_multipolygon(thing))
                name = f"{'w' if thing.from_way() else 'r'}{thing.orig_id()}"
            else:
                shape = shapely.from_wkb(shapes.create_linestring(thing))
                name = f"w{thing.id}"
        except (RuntimeError, osmium.InvalidLocationError):
            continue  # A way with one point left, or an area whose rings do not close.
        if shape.intersects(window):
            yield Feature(name, {tag.k: tag.v for tag in thing.tags}, shape)
