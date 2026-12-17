"""Today's lesser mosques of Samarkand, on the outlines of OpenStreetMap, without a name.

The mosque of a quarter is a hall under a flat roof behind a porch of carved wooden columns, the ayvan, often with a
small minaret. Many built since 1991 have a tiled dome. Only their place and size are known. Where the map gives no
year, they take one that is usual for their quarter.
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
NEAR, SMALLEST = 10_000, 120
# Mecca lies to the west-southwest (about 240 degrees), so the porch of a mosque looks east-northeast.
FRONT = 60.0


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
        start = started(row.tags, rng) or (int(rng.integers(1800, 1910)) if in_old and rng.random() < 0.5 else int(rng.integers(1991, 2020)))
        small = min(width, depth)
        height = float(np.clip(4.5 + 0.15 * small, 6, 10))
        if start < 1991 or rng.random() < 0.5:
            shape: dict = {"kind": "talar", "width": round(width * 0.96, 1), "depth": round(depth * 0.96, 1), "height": round(height, 1),
                           "porch": [round(min(6.0, depth * 0.3), 1), int(np.clip(round(width / 3.2), 4, 12))], "colour": "plaster" if rng.random() < 0.6 else "brick"}
        else:
            shape = {"kind": "iwan", "width": round(width * 0.96, 1), "depth": round(depth * 0.96, 1), "height": round(height, 1), "colour": "brick",
                     "portal": [round(min(width * 0.45, 10), 1), round(height + 4, 1)]}
            if small > 11:
                dome = float(np.clip(small * 0.42, 5, 13))
                shape["dome"] = {"diameter": round(dome, 1), "top": round(height + dome * 1.2, 1), "glaze": "turquoise" if rng.random() < 0.75 else "blue",
                                 "at": [0, round(-depth * 0.15, 1)]}
            if small > 14:
                shape["minarets"] = [{"at": [round(width * 0.42, 1), round(depth * 0.42, 1)], "height": round(float(np.clip(height + 10 + 0.4 * small, 18, 32)), 1)}]
        x, y = corners.mean(axis=0)
        out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(float(turn), 1), "shape": shape,
                    "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        names.add(row.name)
        land.append((shapely.union_all([row.shape, place.rectangle(x, y, width, depth, turn)]), start, place.NOW))
    return out, names, land
