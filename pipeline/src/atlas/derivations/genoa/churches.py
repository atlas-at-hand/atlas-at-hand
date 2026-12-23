"""Today's lesser churches of Genoa: a nave, a front, and a bell tower or a dome on the outline of OpenStreetMap, without a name.

Only their place and size are known. Where the map gives no year, those in the old town take one between the 12th and
the 17th century, and those outside it one of the 16th to the 19th century, when most parishes of the coast and the valleys
got their Baroque churches, or of the 20th.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.ground import Ground
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.today import Outline, dice, started
from atlas.derivations.lisbon.churches import LARGEST, SMALLEST, is_church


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
        if width < 6.5 or row.shape.area < 0.55 * width * depth:
            continue
        middle = corners.mean(axis=0)
        ends = [middle + long / 2, middle - long / 2]
        near = [streets.geometries[streets.nearest(shapely.Point(e))].distance(shapely.Point(e)) for e in ends]
        ahead = ends[int(np.argmin(near))] - middle
        turn = float(np.degrees(np.arctan2(ahead[0], ahead[1])) % 360)
        in_old = old.contains(row.middle)
        start = started(row.tags, rng) or (int(rng.integers(1130, 1690)) if in_old else
                                           int(rng.integers(1560, 1890)) if rng.random() < 0.65 else int(rng.integers(1925, 1985)))
        height = float(np.clip(6 + 0.48 * width, 9, 19))
        if start < 1450:
            shape: dict = {"kind": "ligure", "width": round(width * 0.95, 1), "depth": round(depth * 0.95, 1), "height": round(height, 1), "open": width < 13, "stripes": bool(rng.random() < 0.4)}
        else:
            shape = {"kind": "baroque", "width": round(width * 0.95, 1), "depth": round(depth * 0.95, 1), "height": round(height, 1), "colour": "ochre" if rng.random() < 0.5 else "plaster"}
            throw = rng.random()
            if depth > 24 and throw < 0.25 and start < 1930:
                diameter = round(min(width * 0.55, 13.0), 1)
                shape["dome"] = {"diameter": diameter, "top": round(height + diameter * 1.1, 1)}
            elif depth > 13 and throw < 0.9:
                shape |= {"towers": round(height * rng.uniform(1.5, 2.0), 1), "tower": round(min(5.5, width * 0.26), 1), "single": True}
        x, y = middle
        out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(turn, 1), "shape": shape,
                    "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        names.add(row.name)
        land.append((row.shape.buffer(3), start, place.NOW))
    return out, names, land
