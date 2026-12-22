"""Trees of Aleppo: the orchards along the Quwayq, groves of olives and pistachios on the plain, the trees in the courts of the old
houses, and today's parks and avenues.

Nobody mapped each orchard, so they are laid out by chance on plots, thick on the strip that the river waters and thin on the dry plain.
A grove lasts until today's houses reach it, and a tree in the court of a house lasts as long as the house.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.damascus.trees import _tracts, courts
from atlas.derivations.delhi.trees import dry

PLOT = (90.0, 65.0)
# The share of plots with trees and the metres between these, along the river and on the plain. The trees stand further apart than in a
# real orchard and are drawn larger, so that there are fewer to draw.
RIVER, PLAIN = (0.62, 13.0, 1.4), (0.045, 15.0, 1.2)
ORCHARD = {"round": 0.85, "olive": 0.15}
GROVE = {"olive": 0.7, "round": 0.3}
# Groves on the plain begin this far, in metres, from the citadel.
NEAR = 1500.0
# Today's houses closer than this, in metres, end the trees around them.
REACH = 30.0
POPLARS = 9.0


def plant(green: list, avenues: list, geography: dict, valley: BaseGeometry, waters, buildings: list[Building], standing: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=944)
    rng = trees.rng
    trees.parks(green, {"round": 0.4, "pine": 0.4, "cypress": 0.2})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden["spread"]), rng):
            trees.add(x, y, rng.uniform(6, 14), "cypress" if rng.random() < 0.25 else "round", first + int(rng.integers(0, 10)), last)
    groves(trees, valley, standing)
    return np.concatenate([dry(trees.all(), waters), courts(buildings, np.random.default_rng(1154))])


def groves(trees: Planting, valley: BaseGeometry, standing: list[Building]) -> None:
    """Plots of fruit trees in rows, some by the river with a line of poplars along one side, each until today's houses reach it."""
    rng = trees.rng
    near = cKDTree(np.array([b.shape.centroid.coords[0] for b in standing]))
    starts = np.array([b.start for b in standing])
    shapely.prepare(valley)
    turn = np.radians(8.0)
    c, s = np.cos(turn), np.sin(turn)
    across, along = PLOT
    span = place.HALF * 1.2
    begins = place.here().first - 10
    for i in np.arange(-span, span, across):
        for j in np.arange(-span, span, along):
            x, y = c * i - s * j + rng.normal(0, 12), s * i + c * j + rng.normal(0, 12)
            if max(abs(x), abs(y)) > place.HALF * 0.97:
                continue
            watered = bool(shapely.contains_xy(valley, x, y))
            share, gap, grow = RIVER if watered else PLAIN
            if rng.random() > share * 2 * _tracts(x, y) or not watered and np.hypot(x, y) < NEAR:
                continue
            own = turn + np.radians(rng.normal(0, 6))
            pc, ps = np.cos(own), np.sin(own)
            wide, deep = across * rng.uniform(0.75, 0.95), along * rng.uniform(0.7, 0.95)
            old = rng.random()
            # Olives spread over the plain mostly in Roman times and again in ours.
            first = begins if old < (0.4 if watered else 0.1) else int(rng.integers(begins, 0)) if old < 0.6 else int(rng.integers(0, 1850 if watered else 1980))
            kinds = ORCHARD if watered else GROVE
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            u, v = np.meshgrid(np.arange(-wide / 2, wide / 2, gap), np.arange(-deep / 2, deep / 2, gap))
            u, v = u.ravel() + rng.normal(0, gap * 0.12, u.size), v.ravel() + rng.normal(0, gap * 0.12, v.size)
            keep = rng.random(u.size) < rng.uniform(0.7, 0.97)
            spots = [(x + pc * a - ps * b, y + ps * a + pc * b, kind) for a, b in zip(u[keep], v[keep], strict=True)]
            if watered and rng.random() < 0.4:
                side = rng.choice([-1, 1]) * deep / 2
                spots += [(x + pc * a - ps * side, y + ps * a + pc * side, "poplar") for a in np.arange(-wide / 2, wide / 2, POPLARS)]
            for px, py, what in spots:
                found = near.query_ball_point((px, py), REACH)
                end = int(min(starts[found])) if found else place.NOW
                if end - first < 30:
                    continue
                if what == "poplar":
                    trees.add(px, py, rng.uniform(14, 22), "cypress", first, end)
                else:
                    trees.add(px, py, (rng.uniform(4, 6) if what == "olive" else rng.uniform(4.5, 9)) * grow, what, first, end)


