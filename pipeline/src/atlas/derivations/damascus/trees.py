"""Trees of Damascus: the orchards of the Ghouta, the poplars along their canals, the trees in the courts of the old
houses, the gardens, and today's parks and avenues.

Nobody mapped each orchard, so they are laid out by chance on plots inside the land that the canals water, thickest
near the city, where the eye comes closest. An orchard lasts until today's houses reach it, and a tree in the court
of a house lasts as long as the house.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import TREES, Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.delhi.trees import dry

# Apricots, walnuts, pomegranates and mulberries are round. Poplars, grown for timber along the canals, are drawn as cypresses.
ORCHARD = {"round": 0.9, "olive": 0.1}
WESTERN = {"round": 0.45, "olive": 0.55}
# The old city's middle, from which the orchards thin out: plots of about 90 by 65 metres, the share of them that are
# orchards, metres between the trees, and how much larger than an average fruit tree they are drawn, within each distance.
# The trees stand further apart than in a real orchard and are drawn larger, so that the plots look as full with half
# as many trees to draw.
MIDDLE = (300.0, -100.0)
PLOT = (90.0, 65.0)
RINGS = ((4_500, 0.6, 14.0, 1.4), (7_000, 0.32, 15.0, 1.25), (place.HALF * 1.5, 0.1, 16.0, 1.07))
# Metres between the poplars of a row.
POPLARS = 9.0
# Today's houses closer than this, in metres, end the orchard trees around them.
REACH = 30.0


def plant(green: list, avenues: list, geography: dict, valley: BaseGeometry, waters, buildings: list[Building], standing: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=661)
    rng = trees.rng
    trees.parks(green, {"round": 0.6, "pine": 0.25, "cypress": 0.15})
    trees.avenues(avenues)
    # The courts of a landmark lie inside its ground, where no tree would stand, so their trees are kept apart.
    inside = []
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = "cypress" if rng.random() < 0.25 else "round"
            tall, start, end = rng.uniform(7, 14), first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW)
            if garden.get("court"):
                inside.append((round(x, 1), round(y, 1), round(float(tall) * 0.6, 1), TREES[kind], start, end))
            else:
                trees.add(x, y, tall, kind, start, end)
    orchards(trees, valley, standing)
    rows = dry(trees.all(), waters)
    return np.concatenate([rows, courts(buildings, np.random.default_rng(1154)), np.array(inside, float).reshape(-1, 6)])


def orchards(trees: Planting, valley: BaseGeometry, standing: list[Building]) -> None:
    """Plots of fruit trees in rows, some with a line of poplars along one side, each until today's houses reach it."""
    rng = trees.rng
    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    near = cKDTree(middles)
    shapely.prepare(valley)
    turn = np.radians(20.0)
    c, s = np.cos(turn), np.sin(turn)
    across, along = PLOT
    span = place.HALF * 1.45
    for i in np.arange(-span, span, across):
        for j in np.arange(-span, span, along):
            # The plots follow the canals' fall to the east, a little turned, each a little out of line.
            x, y = MIDDLE[0] + c * i - s * j + rng.normal(0, 12), MIDDLE[1] + s * i + c * j + rng.normal(0, 12)
            if max(abs(x), abs(y)) > place.HALF * 0.97 or not shapely.contains_xy(valley, x, y):
                continue
            away = float(np.hypot(x - MIDDLE[0], y - MIDDLE[1]))
            _, share, gap, grow = next(ring for ring in RINGS if away < ring[0])
            # Orchards lie together in tracts, with fields between them.
            if rng.random() > share * 2 * _tracts(x, y):
                continue
            own = turn + np.radians(rng.normal(0, 6))
            pc, ps = np.cos(own), np.sin(own)
            wide, deep = across * rng.uniform(0.75, 0.95), along * rng.uniform(0.7, 0.95)
            # Most were there before the first year shown, and the rest came in the following centuries.
            old = rng.random()
            first = -1010 if old < 0.45 else -1010 + int(rng.integers(0, 600)) if old < 0.7 else int(rng.integers(300, 1850))
            kinds = WESTERN if x < -3_000 or y < -4_500 else ORCHARD
            u, v = np.meshgrid(np.arange(-wide / 2, wide / 2, gap), np.arange(-deep / 2, deep / 2, gap))
            u, v = u.ravel() + rng.normal(0, gap * 0.12, u.size), v.ravel() + rng.normal(0, gap * 0.12, v.size)
            # Some plots have gaps, where trees died or were cut.
            keep = rng.random(u.size) < rng.uniform(0.7, 0.97)
            spots = [(x + pc * a - ps * b, y + ps * a + pc * b, "fruit") for a, b in zip(u[keep], v[keep], strict=True)]
            if rng.random() < 0.45:
                # A row of poplars along one side of the plot.
                side = rng.choice([-1, 1]) * deep / 2
                spots += [(x + pc * a - ps * side, y + ps * a + pc * side, "poplar") for a in np.arange(-wide / 2, wide / 2, POPLARS)]
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            for px, py, what in spots:
                end = place.NOW
                found = near.query_ball_point((px, py), REACH)
                if found:
                    end = int(min(starts[found]))
                if end - first < 30:
                    continue
                if what == "poplar":
                    trees.add(px, py, rng.uniform(14, 22), "cypress", first, end)
                else:
                    tall = rng.uniform(4, 6) if kind == "olive" else rng.uniform(5, 9.5) if rng.random() < 0.85 else rng.uniform(10, 15)
                    trees.add(px, py, tall * grow, kind, first, end)


def _tracts(x: float, y: float) -> float:
    """A smooth field from 0 to 1 over the plain, high where orchards lie together."""
    a, b = x / 700.0, y / 700.0
    wave = np.sin(1.3 * a + 0.7 * np.sin(1.1 * b)) + np.sin(1.7 * b - 0.9 * a + 1.3) + 0.5 * np.sin(3.1 * a + 2.3 * b)
    return float(np.clip(0.5 + wave / 4.5, 0, 1))


def courts(buildings: list[Building], rng: np.random.Generator) -> np.ndarray:
    """An orange, lemon or jasmine tree in many a court of the old houses, while the house stands."""
    rows = []
    for b in buildings:
        if not b.shape.interiors or b.start > 1925 or rng.random() > 0.5:
            continue
        court = shapely.Polygon(b.shape.interiors[0])
        if court.area < 30:
            continue
        at = court.representative_point()
        kind = "cypress" if rng.random() < 0.08 else "round"
        rows.append((round(at.x, 1), round(at.y, 1), round(float(rng.uniform(4.5, 8)), 1), TREES[kind], b.start + 5, b.end))
    return np.array(rows, float) if rows else np.empty((0, 6))
