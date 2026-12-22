"""The two seas, the harbour basins and the canal of Corinth in every age, and the land before the canal was cut.

Today's coast and lakes are OpenStreetMap's, but its canal is one of 5.8 kilometres between uneven banks, so the canal is drawn
from its middle line in content/corinth/geography.yaml. The shores that changed are drawn there too, and
alexandria/waters.py works them out. The model of the ground holds the canal's cut only as a soft valley: `cut` fills it up
for the years before the works, and makes it a trench with steep sides for the years after them.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.ops
from PIL import Image
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.alexandria.waters import Changes, today
from atlas.derivations.city import ground, place
from atlas.importers.osm import Feature

# Up to this far from its middle line today's mapped water is the canal's, in metres.
SIDE = 70.0
# The bare ground worked out from the model is a soft valley this far out on either side, so the land between is drawn from there.
RIM = 165.0
# The canal's floor of water in the model reaches this far out, so that no slope of the coarse grid rises from the water.
FLAT = 28.0


def axis(geography: dict) -> shapely.LineString:
    return place.line(geography["canal"]["line"])


def ages(geography: dict, features: list[Feature], inland: list, sea: BaseGeometry) -> Changes:
    """Today's water with the canal between straight banks, and what was other water or land before."""
    line, canal = axis(geography), geography["canal"]
    zone = line.buffer(SIDE, cap_style="flat")
    cut = line.buffer(canal["width"] / 2, cap_style="square")
    # The largest part is the open sea: what the zone leaves of the mapped canal beside it goes.
    _, whole = today(features, inland, sea.difference(zone))
    changes = Changes(whole.union(cut), geography["shores"])
    # The land that the canal was cut through comes first, so that the mouths and harbours, drawn later, win over it.
    mapped = [place.plane(f.shape) for f in features if f.tags.get("water") == "canal"]
    changes.entries.insert(0, (shapely.union_all([zone, *mapped]).buffer(3), [], [(place.here().first, place.year(canal["open"]))]))
    return changes


def crossing(streets: list[dict], geography: dict, today_: BaseGeometry) -> list[tuple[list[dict], BaseGeometry]]:
    """The streets with the water that cuts them: those over the Isthmus are whole until the canal opens, and end at its banks from then on."""
    zone, opened = axis(geography).buffer(SIDE), place.year(geography["canal"]["open"])
    before, after = [], []
    for street in streets:
        over = place.line(street["points"]).intersects(zone) and place.year(street["from"]) < opened
        if over:
            before.append({**street, "to": min(place.year(street["to"]), opened)})
        if not over or place.year(street["to"]) > opened:
            after.append({**street, "from": opened} if over else street)
    return [(before, today_.difference(zone)), (after, today_)]


def straighten(path: Path, geography: dict) -> None:
    """Write the canal into land.webp anew. ground.into measures from cells of 6 metres, whose steps show on banks this close and straight."""
    line, canal = axis(geography), geography["canal"]
    pixels = np.array(Image.open(path).convert("RGB"))
    x, y = ground.centres(place.HALF, pixels.shape[0])
    # Its two ends open into the seas, so they stay as they are.
    inner = shapely.ops.substring(line, 120, line.length - 120)
    near = shapely.contains_xy(inner.buffer(SIDE, cap_style="flat"), x, y)
    depth = canal["width"] / 2 - shapely.distance(shapely.points(x[near], y[near]), line)
    pixels[..., 0][near] = np.clip(np.rint(depth * 2 + 128), 0, 255).astype(np.uint8)
    ground._save(path, pixels)


def cut(heights: ground.Ground, geography: dict) -> tuple[ground.Ground, ground.Ground]:
    """The ground before the canal, and today's with the cut. The canal lies outside the finer middle, which stays as it is."""
    line = np.array(axis(geography).coords)
    (ax, ay), (bx, by) = line[0], line[-1]
    length = np.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / length, (by - ay) / length
    x, y = ground.centres(place.HALF, heights.all.shape[0])
    along = (x - ax) * ux + (y - ay) * uy
    aside = (x - ax) * uy - (y - ay) * ux
    near = (np.abs(aside) < RIM) & (along > -40) & (along < length + 40)
    s, d = np.clip(along[near], 0, length), aside[near]
    rims = [heights.at(ax + ux * s + uy * side, ay + uy * s - ux * side) for side in (-RIM, RIM)]
    part = (d + RIM) / (2 * RIM)
    before, after = heights.all.copy(), heights.all.copy()
    before[near] = np.maximum(rims[0] * (1 - part) + rims[1] * part, 0.5)
    rise = np.clip((np.abs(d) - FLAT) / (geography["canal"]["cut"] - FLAT), 0, 1)
    after[near] = np.minimum(before[near], before[near] * rise * rise * (3 - 2 * rise))
    # The spoil heaps and the bridges' ends leave steps along the rim.
    soft = ndimage.gaussian_filter(before, 1.2)
    before[near] = soft[near]
    return ground.Ground(before, heights.inner), ground.Ground(after, heights.inner)
