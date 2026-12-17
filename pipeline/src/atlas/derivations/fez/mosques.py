"""Today's lesser mosques of Fez: a hall under green tiles and a square minaret on the outline of OpenStreetMap, without a name.

Only their place and size are known. Where the map gives no year, they take one that is usual for their quarter. The
look is the one most of them have: whitewashed walls, a prayer hall under rows of green tiled roofs, and a square
minaret at a corner of the front.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.baghdad.mosques import is_mosque
from atlas.derivations.city import place
from atlas.derivations.city.ground import Ground
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.today import Outline, dice, started

# Within this many metres of the middle, and not smaller than this many square metres.
NEAR, SMALLEST = 9_000, 120
# The mosques of Fez face Mecca to the south-east, as the Qarawiyyin does, so their fronts look north-west.
FRONT = 300.0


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
        start = started(row.tags, rng) or (int(rng.integers(1300, 1900)) if in_old and rng.random() < 0.6 else int(rng.integers(1900, 1960)) if in_old else int(rng.integers(1960, 2015)))
        small = min(width, depth)
        height = float(np.clip(4.5 + 0.15 * small, 6, 11))
        shape: dict = {"kind": "jamaa", "width": round(width * 0.96, 1), "depth": round(depth * 0.96, 1), "height": round(height, 1),
                       "colour": "white" if start > 1950 or rng.random() < 0.6 else "ochre", "roofs": "green" if start < 1960 or rng.random() < 0.5 else "flat",
                       "minaret": {"at": [round(width * (0.38 if rng.random() < 0.5 else -0.38), 1), round(depth * 0.4, 1)],
                                   "height": round(float(np.clip(height + 8 + 0.6 * small, 14, 40)), 1)}}
        if small > 22:
            shape["court"] = [round(width * 0.45, 1), round(depth * 0.3, 1)]
        x, y = corners.mean(axis=0)
        out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(float(turn), 1), "shape": shape,
                    "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        names.add(row.name)
        land.append((shapely.union_all([row.shape, place.rectangle(x, y, width, depth, turn)]), start, place.NOW))
    return out, names, land
