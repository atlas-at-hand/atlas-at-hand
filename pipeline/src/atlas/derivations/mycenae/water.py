"""The gulf of Argos in every age, and the streams of the plain.

content/mycenae/geography.yaml says for each age where the land ended, as a line from the western shore to Nafplio. South of
it, ground that is low today was water. The ground is today's, since nobody can say how deep the rivers' mud lies everywhere,
so the old bay lies on the level of today's plain, up to six metres above the sea's. The ground that Nafplio won from the
sea, and the bed of the stream that ran past Tiryns until a dam turned it away, are drawn by hand too.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.derivations.troy.water import SMOOTH, _whole, beds, low
from atlas.importers.osm import Feature

# Beds that the map draws as water but that are dry all year but for a few days.
DRY = ("w1391246972", "w1391252465", "w868152569")

# The shore south of Lerna, whose mound has always stood beside the sea: a little inland of today's.
LERNA = ((-3150, -12_950), (-3450, -11_700), (-3590, -11_000), (-3660, -10_600))


def lakes(inland: list, features: list[Feature], sea: BaseGeometry) -> BaseGeometry:
    dry = shapely.union_all([place.plane(f.shape) for f in features if f.id in DRY and f.shape.geom_type.endswith("Polygon")])
    return shapely.union_all([p for p in inland if p.area > 3000 and not p.within(sea.buffer(5)) and p.intersection(dry).area < 0.5 * p.area])


def bay(geography: dict, heights: ground.Ground) -> list[tuple[int, BaseGeometry]]:
    """The water south of the front of each age, on ground that is low today."""
    out = []
    for age in geography["bay"]:
        front = [place.spot(p) for p in age["front"]]
        south = shapely.Polygon([*front, (3300, -8800), (3000, -9300), (2500, -12950), *LERNA])
        out.append((place.year(age["until"]), low(heights, rough(shapely.make_valid(south), 40, 700), age["below"])))
    return out


def ages(geography: dict, sea: BaseGeometry, lakes: BaseGeometry, streams: dict[str, BaseGeometry], heights: ground.Ground) -> Waters:
    """Today's water, and the whole water until each year in which the shore or a stream changed."""
    dug = {name: place.year(y) for name, y in geography["rivers_from"].items()}
    fills = [(place.year(f["until"]), place.area(f["area"])) for f in geography["fills"]]
    old = [(place.year(r["until"]), place.line(r["points"]).buffer(r["width"] / 2)) for r in geography["old_rivers"]]
    bays = bay(geography, heights)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    found = []
    for until in sorted({u for u, _ in (*bays, *fills, *old)} | set(dug.values())):
        parts = [sea, *(shape for name, shape in streams.items() if dug.get(name, -9999) < until), *(shape for u, shape in (*fills, *old) if until <= u)]
        parts += [shape for u, shape in bays if until <= u][:1]
        found.append((until, _whole(parts).intersection(window)))
    return Waters(_whole([sea, lakes, *streams.values()]).intersection(window), found)


def levelled(heights: ground.Ground, wet: BaseGeometry) -> ground.Ground:
    """The same ground without dykes and banks where the bay once lay."""
    grids = []
    for grid, half, middle in ((heights.all, place.HALF, (0.0, 0.0)), (heights.inner, place.INNER, heights.fine)):
        step = 2 * half / grid.shape[0]
        x, y = ground.centres(half, grid.shape[0], middle)
        inside = shapely.contains_xy(wet, x.ravel(), y.ravel()).reshape(x.shape).astype(float)
        weight = ndimage.gaussian_filter(inside, SMOOTH / step)
        mean = ndimage.gaussian_filter(grid * inside, SMOOTH / step) / np.maximum(weight, 1e-3)
        share = np.clip(ndimage.gaussian_filter(inside, 25 / step) * 2 - 1, 0, 1)
        grids.append(grid * (1 - share) + mean * share)
    return ground.Ground(*grids, heights.fine)


__all__ = ["ages", "beds", "lakes", "levelled"]
