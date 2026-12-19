"""Trees of Jerusalem: the olive groves on the terraced hills, the gardens of the churches and the Haram, the trees in
the courts of old houses, and today's parks and avenues.

Nobody mapped each grove of the past, so they are laid out by chance in plots on the hills west of the watershed,
thickest near the city, where the eye comes closest. A grove lasts until today's houses reach it. East of the
watershed, in the desert of Judea, no trees are drawn but in today's parks.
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

# Plots of about 60 by 40 metres, the terraces of a family, and within each distance from the Old City the share of
# them that are groves, the metres between the trees, and how much larger than an average olive tree they are drawn.
# The trees stand further apart than in a real grove and are drawn larger, so that there are fewer to draw.
MIDDLE = (-150.0, 100.0)
PLOT = (60.0, 40.0)
RINGS = ((3_000, 0.32, 11.0, 1.3), (6_500, 0.16, 12.0, 1.2), (place.HALF * 1.5, 0.05, 13.0, 1.1))
# Today's houses closer than this, in metres, end the grove trees around them.
REACH = 25.0


def plant(green: list, avenues: list, geography: dict, waters, buildings: list[Building], standing: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1860)
    rng = trees.rng
    trees.parks(green, {"round": 0.35, "pine": 0.45, "cypress": 0.2})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        olive = "Gethsemane" in garden["name"]
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = "olive" if olive else "cypress" if rng.random() < 0.35 else "round"
            tall = rng.uniform(5, 8) if olive else rng.uniform(7, 14)
            trees.add(x, y, tall, kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW))
    groves(trees, place.area(geography["groves"]), standing)
    rows = dry(trees.all(), waters)
    return np.concatenate([rows, courts(buildings, np.random.default_rng(1187))])


def groves(trees: Planting, hills: BaseGeometry, standing: list[Building]) -> None:
    """Plots of olive trees on the terraces, each until today's houses reach it."""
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
            # Most were there before the first year shown, and the rest came in the following centuries.
            old = rng.random()
            first = place.here().first if old < 0.5 else int(rng.integers(-1000, 1900))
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
                trees.add(px, py, rng.uniform(4, 6.5) * grow, "olive", first, end)


def _tracts(x: float, y: float) -> float:
    """A smooth field from 0 to 1 over the hills, high where groves lie together."""
    a, b = x / 600.0, y / 600.0
    wave = np.sin(1.3 * a + 0.7 * np.sin(1.1 * b)) + np.sin(1.7 * b - 0.9 * a + 1.3) + 0.5 * np.sin(3.1 * a + 2.3 * b)
    return float(np.clip(0.5 + wave / 4.5, 0, 1))
