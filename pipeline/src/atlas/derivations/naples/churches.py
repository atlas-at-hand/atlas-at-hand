"""Today's lesser churches of Naples: a nave, a front, and a bell tower or a dome on the outline of OpenStreetMap, without a name.

Only their place and size are known. Where the map gives no year, those in the old city take one between the Angevins and
the 18th century, when most of them were built or given their Baroque shape, and those outside it one of the 16th to the
19th century or of the 20th.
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
        if width < 7 or row.shape.area < 0.55 * width * depth:
            continue
        middle = corners.mean(axis=0)
        ends = [middle + long / 2, middle - long / 2]
        near = [streets.geometries[streets.nearest(shapely.Point(e))].distance(shapely.Point(e)) for e in ends]
        ahead = ends[int(np.argmin(near))] - middle
        turn = float(np.degrees(np.arctan2(ahead[0], ahead[1])) % 360)
        in_old = old.contains(row.middle)
        start = started(row.tags, rng) or (int(rng.integers(1300, 1760)) if in_old else
                                           int(rng.integers(1550, 1900)) if rng.random() < 0.45 else int(rng.integers(1930, 2010)))
        height = float(np.clip(6 + 0.45 * width, 9, 19))
        shape: dict = {"kind": "baroque", "width": round(width * 0.95, 1), "depth": round(depth * 0.95, 1), "height": round(height, 1),
                       "colour": "plaster" if rng.random() < 0.6 else "stone"}
        throw = rng.random()
        if depth > 22 and throw < 0.45 and start < 1930:
            # A dome over the crossing, many of them tiled in yellow and green.
            diameter = round(min(width * 0.6, 14.0), 1)
            shape["dome"] = {"diameter": diameter, "top": round(height + diameter * 1.1, 1)}
        elif depth > 16 and throw < 0.85:
            shape |= {"towers": round(height * rng.uniform(1.3, 1.7), 1), "tower": round(min(6.0, width * 0.24), 1), "single": True}
        x, y = middle
        out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(turn, 1), "shape": shape,
                    "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        names.add(row.name)
        land.append((row.shape.buffer(3), start, place.NOW))
    return out, names, land
