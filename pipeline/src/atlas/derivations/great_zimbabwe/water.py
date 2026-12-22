"""The water around Great Zimbabwe: Lake Mutirikwe since the dam was closed, the rivers that it drowned, and the clay pits that
held rain water while the city lived.

Today's lake is OpenStreetMap's. Before the dam the Mutirikwe and its tributaries ran where the lake lies now. Their old
courses there are drawn by hand in content/great_zimbabwe/geography.yaml (`rivers`). The map has no heights from under the lake,
so its ground lies as level as the lake does before there was one. The pits (`pits`) are traced from a published survey.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters

# Smaller water of today is a pool behind a farmer's dam. It stays, but not smaller than this many square metres.
SMALLEST = 1500


def rivers(geography: dict) -> BaseGeometry:
    return shapely.union_all([place.line(r["points"]).buffer(r["width"] / 2) for r in geography["rivers"]])


def ages(geography: dict, today: list) -> Waters:
    """Today's water, and all of it until each year in which it changed."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    beds = rivers(geography).intersection(window)
    now = shapely.union_all([*(p for p in today if p.area > SMALLEST), beds]).buffer(0)
    pits = shapely.union_all([place.area(p) for p in geography["pits"]["areas"]])
    dug, left = (place.year(y) for y in geography["pits"]["years"])
    return Waters(now, [(dug, beds), (left, beds.union(pits)), (place.year(geography["dam"]["year"]), beds)])


def dam(geography: dict, heights: ground.Ground) -> list[dict]:
    """The dam's wall of concrete, a little above the ground at its two ends and down to the river below it."""
    entry = geography["dam"]
    points = np.array(place.line(entry["points"]).segmentize(15).coords)
    around = np.concatenate([heights.at(points[:, 0] + dx, points[:, 1] + dy) for dx, dy in ((0, 0), (45, -45), (90, -90))])
    top = float(heights.at(points[[0, -1], 0], points[[0, -1], 1]).max()) + 1
    return [{"kind": "wall", "name": entry["name"], "from": place.year(entry["year"]), "to": place.NOW, "width": 6, "height": round(top - float(around.min()), 1),
             "surface": "concrete", "points": [[round(x, 1), round(y, 1), round(float(around.min()) - 2, 1), round(top, 1)] for x, y in points.tolist()]}]
