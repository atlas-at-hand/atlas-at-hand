"""Today's lesser mosques of Delhi: a prayer hall with domes, and minarets on the larger ones, on the outline of OpenStreetMap.

Only their place and size are known. Where the map gives no year, they take one that is usual for their quarter.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.mosques import is_mosque
from atlas.derivations.city import place
from atlas.derivations.city.ground import Ground
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.today import Outline, dice, started

# Within this many metres of the middle, and not smaller than this many square metres.
NEAR, SMALLEST = 9_000, 120
# Mecca lies to the west, a little south, so the front of a mosque looks east.
FRONT = 86.0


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
        if min(width, depth) < 8 or row.shape.area < 0.55 * width * depth:
            continue
        in_old = old.contains(row.middle)
        start = started(row.tags, rng) or (int(rng.integers(1650, 1857)) if in_old and rng.random() < 0.5 else int(rng.integers(1860, 1960)) if in_old else int(rng.integers(1950, 2015)))
        small = min(width, depth)
        height = float(np.clip(4 + 0.2 * small, 6, 11))
        colour = "red" if start < 1860 and rng.random() < 0.5 else "white" if rng.random() < 0.5 else "plaster"
        shape: dict = {"kind": "masjid", "width": round(width * 0.96, 1), "depth": round(depth * 0.96, 1), "height": round(height, 1),
                       "hall": [round(width * 0.96, 1), round(depth * 0.96, 1), round(height, 1)], "court": False, "colour": colour}
        if small > 10:
            dome = float(np.clip(small * 0.3, 4, 11))
            shape["domes"] = 3 if width > 3.2 * dome else 1
            shape["dome"] = {"diameter": round(dome, 1), "top": round(height + dome * 1.1, 1), "bulb": True, "surface": "white"}
        if small > 13:
            shape["minarets"] = round(float(np.clip(height + 8 + 0.6 * small, 18, 40)), 1)
        x, y = corners.mean(axis=0)
        out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(float(turn), 1), "shape": shape,
                    "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        names.add(row.name)
        land.append((shapely.union_all([row.shape, place.rectangle(x, y, width, depth, turn)]), start, place.NOW))
    return out, names, land
