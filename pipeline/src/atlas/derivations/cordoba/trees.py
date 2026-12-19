"""Trees of Córdoba: the orange trees of the mosque's court and the palaces' gardens, the trees in the patios of the old
houses, the orchards (huertas) by the river and around the walls, the olive groves of the sierra's foot and the campiña,
the poplars, tamarisks and reeds along the Guadalquivir, the holm oaks and pines of the Sierra Morena, and today's parks
and avenues.

Nobody mapped each orchard or grove, so they are laid out by chance on plots inside the areas drawn in
content/cordoba/geography.yaml (fez/trees.py). A grove lasts until today's houses reach it, and a tree in a patio as
long as its house.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import TREES, Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.fez.trees import _near, groves, orchard

# Holm oaks are round and low, with pines among them in the sierra.
SIERRA = {"round": 0.7, "pine": 0.2, "olive": 0.1}
PARKS = {"round": 0.55, "palm": 0.15, "cypress": 0.15, "pine": 0.15}
# Oranges, figs, pomegranates and quinces in the orchards are round; cypresses and palms stand among them.
ORCHARD = {"round": 0.88, "cypress": 0.06, "palm": 0.06}


def plant(green: list, geography: dict, waters, buildings: list[Building], standing: list[Building], avenues: list, old: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1236)
    rng = trees.rng
    trees.parks(green, PARKS)
    trees.avenues(avenues)
    inside = []
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        points = orchard(shape, garden["rows"], rng) if "rows" in garden else scatter(shape, int(shape.area / garden.get("spread", 200)), rng)
        for x, y in points:
            kind = "cypress" if rng.random() < garden.get("cypresses", 0.1) else "palm" if rng.random() < garden.get("palms", 0.08) else "round"
            tall, start, end = rng.uniform(5, 11), first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 20)), place.NOW)
            if garden.get("court"):
                # The courts of a landmark lie inside its ground, where no tree would stand, so their trees are kept apart.
                inside.append((round(x, 1), round(y, 1), round(float(tall) * 0.7, 1), TREES[kind], start, end))
            else:
                trees.add(x, y, tall, kind, start, end)
    near = _near(standing)
    huertas = shapely.union_all([place.area(area) for area in geography["huertas"]])
    groves(trees, huertas, near, ORCHARD, angle=-30.0, poplars=0.4, first=(-150, 0.5))
    olives = shapely.union_all([place.area(area) for area in geography["olives"]]).difference(huertas)
    groves(trees, olives, near, {"olive": 1.0}, angle=-30.0, poplars=0.0, first=(-150, 0.35))
    sierra = shapely.union_all([place.area(area) for area in geography["sierra"]])
    for x, y in scatter(sierra, int(sierra.area / 900), rng):
        kind = rng.choice(list(SIERRA), p=list(SIERRA.values()))
        trees.add(x, y, rng.uniform(5, 9) if kind != "pine" else rng.uniform(9, 15), kind, place.here().first, place.NOW)
    banks(trees, waters.today)
    return np.concatenate([trees.all(), courts(old + standing, np.random.default_rng(929)), np.array(inside, float).reshape(-1, 6)])


def banks(trees: Planting, river) -> None:
    """Poplars, ashes, willows and tamarisks along the Guadalquivir and on its islands."""
    rng = trees.rng
    for line in shapely.get_parts(shapely.boundary(river)):
        if line.length < 400:
            continue
        for at in np.arange(rng.uniform(0, 9), line.length, 9.0):
            if rng.random() < 0.35:
                continue
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            norm = max(float(np.hypot(dx, dy)), 1e-6)
            side = rng.choice([-1, 1]) * rng.uniform(3, 14)
            kind = "cypress" if rng.random() < 0.25 else "round"
            trees.add(p.x - dy / norm * side, p.y + dx / norm * side, rng.uniform(8, 17), kind, place.here().first, place.NOW)


def courts(buildings: list[Building], rng: np.random.Generator) -> np.ndarray:
    """Orange and lemon trees, a palm or a fig in the patios of many old houses, while the house stands."""
    rows = []
    for b in buildings:
        if not b.shape.interiors or b.start > 1940 or b.kind not in ("whitewashed", "courtyard", "domus", "plastered") or rng.random() > 0.5:
            continue
        court = shapely.Polygon(b.shape.interiors[0])
        if court.area < 20:
            continue
        at = court.representative_point()
        kind = "palm" if rng.random() < 0.1 else "cypress" if rng.random() < 0.04 else "round"
        rows.append((round(at.x, 1), round(at.y, 1), round(float(rng.uniform(3.5, 7)), 1), TREES[kind], b.start + 5, b.end))
    return np.array(rows, float) if rows else np.empty((0, 6))
