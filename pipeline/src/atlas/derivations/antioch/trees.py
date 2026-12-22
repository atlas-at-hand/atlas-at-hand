"""Trees of Antioch: the laurels and cypresses of Daphne, gardens and orchards in the plain and within the walls, olives on the slopes, and today's parks.

Nobody mapped each, so they are laid out by chance. The plain between the river and the lake was gardens and fields, and the feet of the mountains are
olive country, as today.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.delhi.trees import dry

KINDS = {"garden": {"round": 0.62, "olive": 0.2, "cypress": 0.18}, "laurel": {"round": 0.62, "cypress": 0.38}}
# Groves of olives and fruit over the country: how many, metres between their trees, and how steep the ground may be.
GROVES, GAP, STEEP = 560, 15.0, 0.3
# Loose trees and bushes on the slopes.
LOOSE = 5200


def plant(green: list, avenues: list, geography: dict, waters, towns: BaseGeometry, buildings: list[Building], standing: list[Building], heights: ground.Ground) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=526)
    rng = trees.rng
    trees.parks(green, {"round": 0.45, "pine": 0.4, "cypress": 0.15})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        kinds = KINDS[garden.get("kind", "garden")]
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            trees.add(x, y, rng.uniform(6, 14) if kind != "olive" else rng.uniform(4, 6), kind, first + int(rng.integers(0, 15)), min(last + int(rng.integers(0, 15)), place.NOW))
    country(trees, geography, towns, standing, heights)
    return dry(trees.all(), waters)


def country(trees: Planting, geography: dict, towns: BaseGeometry, standing: list[Building], heights: ground.Ground, since: int = -306) -> None:
    """Groves in rows and loose trees outside the city from the year `since` on, each until today's houses reach it."""
    rng = trees.rng
    near = cKDTree(np.array([b.shape.centroid.coords[0] for b in standing]))
    starts = np.array([b.start for b in standing])
    valley = place.area(geography["valley"])
    shapely.prepare(valley)
    shapely.prepare(towns)
    done = 0
    for x, y in rng.uniform(-place.HALF * 0.96, place.HALF * 0.96, (GROVES * 6, 2)):
        if done >= GROVES or shapely.contains_xy(towns, x, y):
            continue
        if _slope(heights, x, y) > STEEP or heights.at(x, y)[0] > 420:
            continue
        # More of them near the city, where one looks closer.
        if rng.random() > 1.25 - np.hypot(x, y) / 12_000:
            continue
        done += 1
        flat = shapely.contains_xy(valley, x, y)
        first = since if rng.random() < 0.5 else int(rng.integers(-250, 1800))
        turn = rng.uniform(0, np.pi)
        c, s = np.cos(turn), np.sin(turn)
        wide, deep = rng.uniform(50, 110), rng.uniform(40, 90)
        u, v = np.meshgrid(np.arange(-wide / 2, wide / 2, GAP), np.arange(-deep / 2, deep / 2, GAP))
        for a, b in zip(u.ravel(), v.ravel(), strict=True):
            if rng.random() < 0.12:
                continue
            _until(trees, near, starts, x + c * a - s * b, y + s * a + c * b, ("round" if flat and rng.random() < 0.75 else "olive"), rng.uniform(4.5, 8.5) if flat else rng.uniform(4, 6.5), first)
    for x, y in rng.uniform(-place.HALF * 0.97, place.HALF * 0.97, (LOOSE, 2)):
        if not shapely.contains_xy(towns, x, y) and not shapely.contains_xy(valley, x, y):
            _until(trees, near, starts, x, y, str(rng.choice(["round", "olive", "pine"], p=[0.55, 0.3, 0.15])), rng.uniform(3.5, 9), since)


def _until(trees: Planting, near: cKDTree, starts: np.ndarray, x: float, y: float, kind: str, height: float, first: int) -> None:
    found = near.query_ball_point((x, y), 28)
    end = int(min(starts[found])) if found else place.NOW
    if end - first >= 30:
        trees.add(x, y, height, kind, first, end)


def _slope(heights: ground.Ground, x: float, y: float) -> float:
    around = heights.at(np.array([x - 40, x + 40, x, x]), np.array([y, y, y - 40, y + 40]))
    return float(np.hypot(around[1] - around[0], around[3] - around[2]) / 80)
