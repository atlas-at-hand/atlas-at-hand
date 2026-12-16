"""Today's lesser mosques of Cairo: a hall, a dome and a minaret on the outline of OpenStreetMap, without a name.

Only their place and size are known. Where the map gives no year, they take one that is usual for their quarter.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.ground import Ground
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.today import Outline, dice, started

# Within this many metres of the middle, and not smaller than this many square metres.
NEAR, SMALLEST = 7_500, 150
# Mecca lies to the southeast, so the front of a mosque looks this way.
FRONT = 316.0


def is_mosque(row: Outline) -> bool:
    return row.tags.get("building") == "mosque" or (row.tags.get("amenity") == "place_of_worship" and row.tags.get("religion") == "muslim")


def minor(rows: list[Outline], heights: Ground, old: BaseGeometry, taken: BaseGeometry) -> tuple[list[dict], set[str], list[tuple]]:
    """The mosques for the index, the names of their outlines, and their land with its years."""
    out, names, land = [], set(), []
    shapely.prepare([old, taken])
    for row in rows:
        if not is_mosque(row) or np.hypot(row.middle.x, row.middle.y) > NEAR or row.shape.area < SMALLEST or taken.contains(row.middle):
            continue
        rng = dice(row.name)
        corners = box_around(row.shape)
        side = corners[1] - corners[0]
        axis = np.degrees(np.arctan2(side[0], side[1]))
        turn = min((axis + quarter for quarter in (0, 90, 180, 270)), key=lambda a: abs((a - FRONT + 180) % 360 - 180)) % 360
        a = np.radians(turn)
        depth, width = (float(np.ptp(corners @ np.array(v))) for v in ([np.sin(a), np.cos(a)], [np.cos(a), -np.sin(a)]))
        if min(width, depth) < 9 or row.shape.area < 0.55 * width * depth:
            continue
        in_old = old.contains(row.middle)
        start = started(row.tags, rng) or (int(rng.integers(1330, 1800)) if in_old and rng.random() < 0.55 else int(rng.integers(1890, 1960)) if in_old else int(rng.integers(1955, 2012)))
        small = min(width, depth)
        height = float(np.clip(5 + 0.2 * small, 7, 13))
        style = "ottoman" if 1520 < start < 1870 and rng.random() < 0.7 else "mamluk"
        shape: dict = {"kind": "cairene", "width": round(width * 0.96, 1), "depth": round(depth * 0.96, 1), "height": round(height, 1),
                       "minarets": [{"at": [round(width * (0.36 if rng.random() < 0.5 else -0.36), 1), round(depth * 0.38, 1)], "height": round(float(np.clip(height + 10 + 0.5 * small, 22, 48)), 1), "style": style}]}
        if start > 1800:
            shape["colour"] = "white" if rng.random() < 0.4 else "plaster"
        if small > 14:
            dome = float(np.clip(small * 0.36, 5, 14))
            shape["domes"] = [{"at": [0, round(-depth * 0.12, 1)], "diameter": round(dome, 1), "top": round(height + dome * 1.15, 1), "style": "plain" if rng.random() < 0.6 else "carved"}]
        x, y = corners.mean(axis=0)
        out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(float(turn), 1), "shape": shape,
                    "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        names.add(row.name)
        land.append((shapely.union_all([row.shape, place.rectangle(x, y, width, depth, turn)]), start, place.NOW))
    return out, names, land
