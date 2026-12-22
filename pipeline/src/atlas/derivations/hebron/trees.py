"""Trees of Hebron: the vineyards and olive groves on the terraced hills, the oaks that stood there before, the trees in the
courts of old houses, and today's parks and streets.

Nobody mapped each plot of the past, so they are laid out by chance on the hills west of the desert, thickest near the
town, where the eye comes closest. A plot lasts until today's houses reach it. East of the watershed, where the desert of
Judea begins, no trees are drawn but in today's parks.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.damascus.trees import courts
from atlas.derivations.delhi.trees import dry

# Plots of about 60 by 40 metres, the terraces of a family, and within each distance from the old town the share of them that
# are planted, the metres between the trees, and how much larger than an average tree they are drawn. They stand further
# apart than in a real grove and are drawn larger, so that there are fewer to draw.
MIDDLE = (-2950.0, -100.0)
PLOT = (60.0, 40.0)
RINGS = ((3_000, 0.36, 13.5, 1.45), (7_000, 0.17, 15.0, 1.35), (place.HALF * 3, 0.05, 16.0, 1.2))
# The share of the plots that are vineyards, for which Hebron has been known since the Bible. The rest are olives.
VINES = 0.5
# Today's houses closer than this, in metres, end the grove trees around them.
REACH = 25.0


def plant(green: list, avenues: list, geography: dict, waters, buildings: list[Building], standing: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1886)
    rng = trees.rng
    trees.parks(green, {"round": 0.35, "pine": 0.45, "cypress": 0.2})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        kinds = garden.get("kinds", ["olive", "round"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = str(rng.choice(kinds))
            tall = rng.uniform(5, 8) if kind == "olive" else rng.uniform(7, 14)
            trees.add(x, y, tall, kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW))
    groves(trees, place.area(geography["groves"]), standing)
    rows = dry(trees.all(), waters)
    return np.concatenate([rows, courts(buildings, np.random.default_rng(1187))])


def groves(trees: Planting, hills: BaseGeometry, standing: list[Building]) -> None:
    """Plots of vines and olive trees on the terraces, each until today's houses reach it, and oaks where one was not yet planted."""
    rng = trees.rng
    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    near = cKDTree(middles)
    shapely.prepare(hills)
    across, along = PLOT
    span = place.HALF
    for i in np.arange(-span, span, across):
        for j in np.arange(-span, span, along):
            x, y = i + rng.normal(0, 10), j + rng.normal(0, 10)
            if max(abs(x), abs(y)) > place.HALF * 0.97 or not shapely.contains_xy(hills, x, y):
                continue
            away = float(np.hypot(x - MIDDLE[0], y - MIDDLE[1]))
            _, share, gap, grow = next(ring for ring in RINGS if away < ring[0])
            # Groves lie together on the slopes, with fields of grain and bare rock between them.
            if rng.random() > share * 2 * _tracts(x, y):
                continue
            own = np.radians(rng.uniform(0, 180))
            pc, ps = np.cos(own), np.sin(own)
            wide, deep = across * rng.uniform(0.7, 0.95), along * rng.uniform(0.7, 0.95)
            # The first came with the first walled town, and the rest in the centuries after it.
            first = int(rng.integers(-2900, -2000)) if rng.random() < 0.4 else int(rng.integers(-1000, 1900))
            vines = rng.random() < VINES
            u, v = np.meshgrid(np.arange(-wide / 2, wide / 2, gap), np.arange(-deep / 2, deep / 2, gap))
            u, v = u.ravel() + rng.normal(0, gap * 0.15, u.size), v.ravel() + rng.normal(0, gap * 0.15, v.size)
            keep = rng.random(u.size) < rng.uniform(0.6, 0.95)
            for a, b in zip(u[keep], v[keep], strict=True):
                px, py = x + pc * a - ps * b, y + ps * a + pc * b
                end = place.NOW
                if found := near.query_ball_point((px, py), REACH):
                    end = int(min(starts[found]))
                if end - first < 30:
                    continue
                if vines:
                    # Bushes of vines, lower than any tree.
                    trees.add(px, py, rng.uniform(1.8, 2.8) * grow, "round", first, end)
                else:
                    trees.add(px, py, rng.uniform(4, 6.5) * grow, "olive", first, end)
                if rng.random() < 0.3:
                    trees.add(px, py, rng.uniform(4, 8), "round", place.here().first, first - 30)


def _tracts(x: float, y: float) -> float:
    """A smooth field from 0 to 1 over the hills, high where groves lie together."""
    a, b = x / 600.0, y / 600.0
    wave = np.sin(1.3 * a + 0.7 * np.sin(1.1 * b)) + np.sin(1.7 * b - 0.9 * a + 1.3) + 0.5 * np.sin(3.1 * a + 2.3 * b)
    return float(np.clip(0.5 + wave / 4.5, 0, 1))
