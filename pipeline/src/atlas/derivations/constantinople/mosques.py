"""Today's lesser mosques near the old towns: a dome and a minaret on the outline of OpenStreetMap, without a name.

Only their place and size are known. Where the map gives no year, they take one that is usual for their quarter.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.ground import Ground
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.today import Outline, dice, started
from atlas.derivations.constantinople.shores import Shores

# Within this many metres of the middle, and not smaller than this many square metres.
NEAR, SMALLEST = 6_000, 170
# Mecca lies to the southeast, so the front of a mosque looks this way.
FRONT = 331.0
# Roughly when a quarter's lesser mosques were built: inside the land walls, in the other old towns, and elsewhere.
WALLED, TOWNS, NEW = (1460, 1720), (1550, 1860), (1955, 2012)


def is_mosque(row: Outline) -> bool:
    return row.tags.get("building") == "mosque" or (row.tags.get("amenity") == "place_of_worship" and row.tags.get("religion") == "muslim")


def minor(rows: list[Outline], heights: Ground, walled, towns, shores: Shores, taken) -> tuple[list[dict], set[str], list[tuple]]:
    """The mosques for the index, the names of their outlines, and their land with its years."""
    out, names, land = [], set(), []
    for row in rows:
        x, y = row.middle.x, row.middle.y
        if not is_mosque(row) or np.hypot(x, y) > NEAR or row.shape.area < SMALLEST or taken.contains(row.middle):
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
        # The porch stands inside the outline.
        hall = min(depth * 0.8, width * 1.15)
        dome = min(0.72 * min(width, hall), 24)
        height = float(np.clip(4.5 + 0.28 * min(width, hall), 6, 13))
        known = started(row.tags, rng)
        start = known or int(rng.integers(*(WALLED if walled.contains(row.middle) else TOWNS if towns.contains(row.middle) else NEW)))
        if won := shores.land_since(row.middle):
            start = max(start, won)
        cx, cy = corners.mean(axis=0)
        back = (depth - hall) / 2 * 0.5
        x, y = cx - np.sin(a) * back, cy - np.cos(a) * back
        tall = float(np.clip(18 + 0.75 * min(width, hall), 24, 42))
        shape = {"kind": "mosque", "width": round(width * 0.94, 1), "depth": round(hall, 1), "height": round(height, 1), "dome": round(dome, 1),
                 "top": round(height + dome * 0.72, 1), "halves": 0, "colour": "white" if start > 1830 and rng.random() < 0.4 else "stone",
                 "minarets": [{"at": [round(-width / 2, 1), round(hall / 2, 1)], "height": round(tall, 1), "galleries": 2 if start > 1950 and tall > 34 else 1}]}
        out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(float(turn), 1), "shape": shape,
                    "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        names.add(row.name)
        land.append((shapely.union_all([row.shape, place.rectangle(x, y, width, hall, turn)]), start, place.NOW))
    return out, names, land
