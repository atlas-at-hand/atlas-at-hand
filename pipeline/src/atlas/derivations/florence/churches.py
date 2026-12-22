"""Today's lesser churches of Florence: a nave under tiles, a front, and a bell tower on some, on the outline of OpenStreetMap, without a name.

Only their place and size are known. Where the map gives no year, those inside the walls take one between the 11th and the
15th century, when most of the old parishes and convents were built, and those outside one of the same years for most, of
the small country parishes, or of the 20th century.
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
        if width < 6 or row.shape.area < 0.55 * width * depth:
            continue
        middle = corners.mean(axis=0)
        ends = [middle + long / 2, middle - long / 2]
        near = [streets.geometries[streets.nearest(shapely.Point(e))].distance(shapely.Point(e)) for e in ends]
        ahead = ends[int(np.argmin(near))] - middle
        turn = float(np.degrees(np.arctan2(ahead[0], ahead[1])) % 360)
        start = started(row.tags, rng) or (int(rng.integers(1040, 1450)) if old.contains(row.middle) or rng.random() < 0.6 else int(rng.integers(1925, 1985)))
        modern = start > 1900
        height = float(np.clip(5 + 0.5 * width, 8, 17))
        shape: dict = {"kind": "toscana", "width": round(width * 0.95, 1), "depth": round(depth * 0.95, 1), "height": round(height, 1), "open": True,
                       "front": "plaster" if modern or rng.random() < 0.4 else "stone" if rng.random() < 0.3 else "rough"}
        if depth > 15 and rng.random() < 0.7:
            side = round(min(4.6, width * 0.3), 1)
            shape["tower"] = {"x": round((width / 2 + side * 0.3) * rng.choice([-1, 1]), 1), "y": round(-depth * 0.32, 1), "side": side, "height": round(height * rng.uniform(1.35, 1.75), 1)}
        x, y = middle
        out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(turn, 1), "shape": shape,
                    "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        names.add(row.name)
        land.append((row.shape.buffer(3), start, place.NOW))
    return out, names, land
