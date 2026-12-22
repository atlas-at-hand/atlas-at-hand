"""The Orontes at Antioch: today's bed between concrete banks, the natural one before it, the arm that made the island, and the Lake of Antioch.

Today's water is OpenStreetMap's. The river of the past keeps to today's middle line, because the loop it makes in the north is the head of the ancient
island. The lost arm and the lake are drawn by hand in content/antioch/geography.yaml.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Water that is smaller than this, in square metres, is a tank or a pool.
SMALLEST = 3000


def today(features: list[Feature], inland: list[shapely.Polygon], river: dict) -> tuple[BaseGeometry, BaseGeometry]:
    """The rivers of today, and all water of today that is large enough to read as water."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    banks = [shapely.make_valid(place.plane(f.shape)) for f in features if f.tags.get("water") == "river" and f.shape.geom_type.endswith("Polygon")]
    rivers = shapely.union_all([*banks, _lines(features, river, river["widths"]["river"])]).intersection(window)
    ponds = [p for p in inland if p.area > SMALLEST and not rivers.contains(p.representative_point())]
    return rivers, shapely.union_all([rivers, *ponds])


def _lines(features: list[Feature], river: dict, width: float) -> BaseGeometry:
    lines = [place.plane(f.shape) for f in features if f.tags.get("waterway") == "river" and f.tags.get("name") in river["names"] and f.shape.geom_type.endswith("LineString")]
    # The smaller river out of the lake has half the width.
    return shapely.union_all([line.buffer(width / 2 * (1 if f == river["names"][0] else 0.6)) for line, f in zip(lines, _names(features, river), strict=True)])


def _names(features: list[Feature], river: dict) -> list[str]:
    return [f.tags["name"] for f in features if f.tags.get("waterway") == "river" and f.tags.get("name") in river["names"] and f.shape.geom_type.endswith("LineString")]


def waters(geography: dict, features: list[Feature], whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which an arm silted up, the lake was drained or the river got its new bed."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    entry = geography["river"]
    channelled = place.year(entry["channelled"])
    natural = rough(_lines(features, entry, entry["before"]), 5, 260)
    lake = rough(place.area(entry["lake"]["area"]).buffer(500).buffer(-500), 90, 900)
    arms = [(_bends(place.line(arm["points"])).buffer(arm["width"] / 2), place.year(arm["from"]), place.year(arm["to"])) for arm in entry["arms"]]
    turns = sorted({end for _, _, end in arms} | {channelled})
    ages, start = [], place.here().first
    for end in turns:
        parts = [natural, *(shape for shape, a, b in arms if a <= start < b)]
        if start < place.year(entry["lake"]["to"]):
            parts.append(lake)
        ages.append((end - 1, shapely.union_all(parts).intersection(window)))
        start = end
    return Waters(whole, ages)


def _bends(line: shapely.LineString) -> shapely.LineString:
    """A hand-drawn course with its corners cut off three times over, so that it bends like a river."""
    points = np.array(line.coords)
    for _ in range(3):
        a, b = points[:-1], points[1:]
        points = np.vstack([points[:1], np.stack([0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b], axis=1).reshape(-1, 2), points[-1:]])
    return shapely.LineString(points)
