"""Trees of Seville: the orange trees of the mosque's court, the Alcázar's gardens and the patios, the orchards (huertas)
around the walls, the olive groves of the Aljarafe, the poplars and willows along each course of the river, and today's
parks and avenues.

Nobody mapped each orchard or grove, so they are laid out by chance on plots inside the areas drawn in
content/seville/geography.yaml (fez/trees.py). A grove lasts until today's houses reach it, a tree in a patio as long as
its house, and none stands in the river of its time.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import TREES, Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.cordoba.trees import ORCHARD, courts
from atlas.derivations.delhi.trees import dry
from atlas.derivations.fez.trees import _near, groves, orchard

PARKS = {"round": 0.6, "palm": 0.18, "cypress": 0.07, "pine": 0.15}
# Metres between two places along a bank where a tree may stand, and the share of them that have one.
STEP, SHARE = 11.0, 0.6
# Banks of an age of the river that lasted fewer years than this are left bare.
AGE = 40


def plant(green: list, geography: dict, waters, buildings: list[Building], standing: list[Building], avenues: list, old: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1248)
    rng = trees.rng
    trees.parks(green, PARKS)
    trees.avenues(avenues)
    # The courts of a landmark lie inside its ground, where no tree would stand, so their trees are kept apart.
    inside = []
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        points = orchard(shape, garden["rows"], rng) if "rows" in garden else scatter(shape, int(shape.area / garden.get("spread", 200)), rng)
        for x, y in points:
            kind = "cypress" if rng.random() < garden.get("cypresses", 0.1) else "palm" if rng.random() < garden.get("palms", 0.08) else "round"
            tall, start, end = rng.uniform(5, 11), first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 20)), place.NOW)
            if garden.get("court"):
                inside.append((round(x, 1), round(y, 1), round(float(tall) * 0.7, 1), TREES[kind], start, end))
            else:
                trees.add(x, y, tall, kind, start, end)
    near = _near(standing)
    huertas = shapely.union_all([place.area(area) for area in geography["huertas"]])
    groves(trees, huertas, near, ORCHARD, angle=-30.0, poplars=0.4, first=(-100, 0.3))
    olives = shapely.union_all([place.area(area) for area in geography["olives"]]).difference(huertas)
    groves(trees, olives, near, {"olive": 1.0}, angle=-30.0, poplars=0.0, first=(-100, 0.45))
    banks(trees, waters)
    return np.concatenate([dry(trees.all(), waters), courts(old + standing, np.random.default_rng(829)), np.array(inside, float).reshape(-1, 6)])


def banks(trees: Planting, waters) -> None:
    """Poplars, willows and tamarisks along each course of the river while it ran there."""
    rng, ages, first = trees.rng, [], place.here().first
    for until, shape in [*waters.ages, (place.NOW, waters.today)]:
        if ages and first - ages[-1][0] < AGE:
            # A short age belongs to the one before it.
            ages[-1] = (ages[-1][0], until, shape)
        else:
            ages.append((first, until, shape))
        first = until + 1
    for start, end, river in ages:
        for line in shapely.get_parts(shapely.boundary(river)):
            if line.length < 800:
                continue
            for at in np.arange(rng.uniform(0, STEP), line.length, STEP):
                if rng.random() > SHARE:
                    continue
                p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
                norm = max(q.distance(p), 1e-6)
                side = rng.choice([-1, 1]) * rng.uniform(3, 16)
                x, y = p.x - (q.y - p.y) / norm * side, p.y + (q.x - p.x) / norm * side
                kind = "cypress" if rng.random() < 0.15 else "round"
                trees.add(x, y, rng.uniform(7, 15), kind, start + int(rng.integers(0, 12)), end)
