"""Trees of Lima: willows, molles and fruit trees along the canals and among the fields of the valley, the orchards inside
the Spanish city, the olives of El Olivar, the alamedas, and today's parks, which are watered. Outside the valley the
desert has none."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Ficus, molles and other broad trees, palms, and some pines and casuarinas in the parks.
PARKS = {"round": 0.68, "palm": 0.2, "pine": 0.07, "cypress": 0.05}


def plant(green: list, avenues: list, gardens: list[dict], canals_: list[dict], valley, water, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1535)
    rng = trees.rng
    for shape, dense in green:
        for x, y in scatter(shape, int(shape.area / (dense * 1.3)), rng):
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            trees.add(x, y, rng.uniform(7, 15) if kind != "palm" else rng.uniform(8, 16), str(kind), 1900 + int(rng.integers(0, 80)), place.NOW)
    for garden in gardens:
        shape, first, last = garden["shape"], place.year(garden["from"]), place.year(garden["to"])
        kind = garden.get("trees", "round")
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 120)), rng):
            trees.add(x, y, rng.uniform(5, 9) if kind == "olive" else rng.uniform(6, 12), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 15)), place.NOW))
    for line, start in avenues:
        for at in np.arange(rng.uniform(0, 9), line.length, 9.0):
            p = line.interpolate(at)
            q = line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            norm = max(float(np.hypot(dx, dy)), 1e-6)
            for side in (-1, 1):
                trees.add(p.x - dy / norm * side * 9, p.y + dx / norm * side * 9, rng.uniform(8, 14), "round", start + int(rng.integers(0, 8)), place.NOW)
    canals(trees, canals_)
    country(trees, valley)
    return trees.all()


def canals(trees: Planting, entries: list[dict]) -> None:
    """Willows and molles along the canals of the valley, from when each was dug until houses took their place."""
    rng = trees.rng
    for entry in entries:
        line, start = place.line(entry["points"]), place.year(entry["from"])
        for at in np.arange(rng.uniform(0, 10), line.length, 10.0):
            if rng.random() < 0.3:
                continue
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            norm = max(float(np.hypot(dx, dy)), 1e-6)
            side = rng.choice([-1, 1]) * rng.uniform(2.5, 6)
            trees.add(p.x - dy / norm * side, p.y + dx / norm * side, rng.uniform(6, 12), "round", start + int(rng.integers(0, 60)), place.NOW)


def country(trees: Planting, valley, count: int = 9000) -> None:
    """Small groups of fruit trees, molles and huarangos by the farms and fields, only where the canals reached."""
    rng = trees.rng
    inside = prep(valley)
    for x, y in rng.uniform(-place.HALF, place.HALF, (count, 2)):
        if not inside.contains(shapely.Point(x, y)):
            continue
        for dx, dy in rng.normal(0, 14, (int(rng.integers(2, 7)), 2)):
            start = int(rng.integers(-1800, 1700))
            trees.add(x + dx, y + dy, rng.uniform(4, 9), "round", start, place.NOW)
