"""Today's lesser Orthodox churches of Moscow: walls and onion domes on the outline of OpenStreetMap, without a name.

Only their place and size are known. Where the map gives no year, they take one that is usual for their part of the
town, and their domes take one of the usual colours by chance.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.ground import Ground
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.today import Outline, dice, started

# Not smaller than this many square metres, nor larger: a cathedral of that size is a landmark.
SMALLEST, LARGEST = 60, 2500
# The front of a church faces west, and its altar east.
FRONT = 270.0
GILT = (("gold", 0.45), ("green", 0.2), ("silver", 0.15), ("blue", 0.12), ("black", 0.08))


# The churches under onions, by the denomination OpenStreetMap gives them.
ORTHODOX = ("russian_orthodox", "orthodox", "old_believers")


def is_church(row: Outline, faiths: tuple[str, ...] = ORTHODOX) -> bool:
    tags = row.tags
    if tags.get("building") not in ("church", "chapel", "cathedral", "yes", "temple"):
        return False
    return tags.get("religion") == "christian" and tags.get("denomination", faiths[0]) in faiths


def minor(rows: list[Outline], heights: Ground, old: BaseGeometry, taken: BaseGeometry,
          faiths: tuple[str, ...] = ORTHODOX) -> tuple[list[dict], set[str], list[tuple]]:
    """The churches for the index, the names of their outlines, and their land with its years."""
    out, names, land = [], set(), []
    shapely.prepare([old, taken])
    for row in rows:
        if not is_church(row, faiths) or not SMALLEST <= row.shape.area <= LARGEST or taken.contains(row.middle):
            continue
        rng = dice(row.name)
        corners = box_around(row.shape)
        side = corners[1] - corners[0]
        axis = np.degrees(np.arctan2(side[0], side[1]))
        turn = min((axis + quarter for quarter in (0, 90, 180, 270)), key=lambda a: abs((a - FRONT + 180) % 360 - 180)) % 360
        a = np.radians(turn)
        depth, width = (float(np.ptp(corners @ np.array(v))) for v in ([np.sin(a), np.cos(a)], [np.cos(a), -np.sin(a)]))
        if min(width, depth) < 5 or row.shape.area < 0.5 * width * depth:
            continue
        in_old = old.contains(row.middle)
        # Most in the old town are from the 17th to the 19th century. Farther out, most are new.
        start = started(row.tags, rng) or (int(rng.integers(1650, 1900)) if in_old or rng.random() < 0.35 else int(rng.integers(1995, 2020)))
        small = min(width, depth)
        # A long church is a hall in front of the church proper, which takes the back half.
        body = min(depth, width * 1.25)
        height = float(np.clip(4 + 0.35 * small, 5, 14))
        domes = 5 if small > 14 and rng.random() < 0.5 else 1
        gilt = rng.choice([g for g, _ in GILT], p=[p for _, p in GILT])
        shape: dict = {"kind": "onion", "width": round(width * 0.9, 1), "depth": round(body * 0.9, 1), "height": round(height, 1),
                       "top": round(height + small * 0.9 + 4, 1), "domes": domes, "gilt": str(gilt), "wall": "white" if rng.random() < 0.6 else "plaster" if rng.random() < 0.6 else "red",
                       "apses": 1 if small < 12 else 3}
        if depth > body * 1.3:
            shape["refectory"] = [round(width * 0.8, 1), round((depth - body) * 0.9, 1), round(height * 0.6, 1)]
        x, y = corners.mean(axis=0)
        if "refectory" in shape:
            # The church stands at the back, east, and the hall before it.
            x, y = x - np.sin(a) * (depth - body) / 2, y - np.cos(a) * (depth - body) / 2
        out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(float(turn), 1), "shape": shape,
                    "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        names.add(row.name)
        land.append((row.shape.buffer(4), start, place.NOW))
    return out, names, land
