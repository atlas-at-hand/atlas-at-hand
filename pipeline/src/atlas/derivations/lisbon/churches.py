"""Today's lesser churches of Lisbon: a nave, a front and a bell tower or two on the outline of OpenStreetMap, without a name.

Only their place and size are known. Where the map gives no year, those in the old town take one of the years after the
earthquake, when most of them were rebuilt, and those outside it one of the 20th century.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.ground import Ground
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.today import Outline, dice, started

# Not smaller than this many square metres, nor larger: a church of that size is a landmark.
SMALLEST, LARGEST = 120, 2500


def is_church(row: Outline) -> bool:
    tags = row.tags
    return tags.get("building") in ("church", "chapel", "basilica") or (tags.get("amenity") == "place_of_worship" and tags.get("religion") == "christian" and tags.get("building") == "yes")


def minor(rows: list[Outline], heights: Ground, old: BaseGeometry, taken: BaseGeometry, streets: shapely.STRtree) -> tuple[list[dict], set[str], list[tuple]]:
    """The churches for the index, the names of their outlines, and their land with its years.

    A church's front is the narrow end nearer a street.
    """
    out, names, land = [], set(), []
    shapely.prepare([old, taken])
    for row in rows:
        if not is_church(row) or not SMALLEST <= row.shape.area <= LARGEST or taken.contains(row.middle):
            continue
        rng = dice(row.name)
        corners = box_around(row.shape)
        a, b = corners[1] - corners[0], corners[3] - corners[0]
        long = a if np.hypot(*a) >= np.hypot(*b) else b
        depth, width = float(max(np.hypot(*a), np.hypot(*b))), float(min(np.hypot(*a), np.hypot(*b)))
        if width < 7 or row.shape.area < 0.55 * width * depth:
            continue
        middle = corners.mean(axis=0)
        ends = [middle + long / 2, middle - long / 2]
        near = [streets.geometries[streets.nearest(shapely.Point(e))].distance(shapely.Point(e)) for e in ends]
        ahead = ends[int(np.argmin(near))] - middle
        turn = float(np.degrees(np.arctan2(ahead[0], ahead[1])) % 360)
        in_old = old.contains(row.middle)
        start = started(row.tags, rng) or (int(rng.integers(1757, 1800)) if in_old and rng.random() < 0.7 else int(rng.integers(1600, 1755)) if in_old else
                                           int(rng.integers(1550, 1900)) if rng.random() < 0.3 else int(rng.integers(1930, 2010)))
        height = float(np.clip(5 + 0.45 * width, 8, 18))
        towers = round(height * rng.uniform(1.35, 1.8), 1) if depth > 18 and rng.random() < 0.75 else 0
        shape: dict = {"kind": "baroque", "width": round(width * 0.95, 1), "depth": round(depth * 0.95, 1), "height": round(height, 1),
                       "colour": "plaster" if rng.random() < 0.65 else "stone"}
        if towers:
            shape |= {"towers": towers, "tower": round(min(6.0, width * 0.24), 1), **({"single": True} if rng.random() < 0.55 else {})}
        x, y = middle
        out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(turn, 1), "shape": shape,
                    "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        names.add(row.name)
        land.append((row.shape.buffer(3), start, place.NOW))
    return out, names, land
