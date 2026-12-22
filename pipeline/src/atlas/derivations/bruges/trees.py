"""Trees of Bruges: the limes along its canals and on the ramparts, the gardens and orchards inside the walls, today's
parks and avenues, the pines and oaks of the sandy south, and a few around the farms of the polders."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.amsterdam.trees import _canals
from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

KINDS = {"round": 0.86, "scots": 0.14}
# Trees along the canals from the 18th century: metres from the water's edge, metres apart, and the share that is left.
QUAY, APART, SHARE = 5.0, 13.0, 0.45
# The poplars along the Damse Vaart, planted in the 19th century, this many metres apart.
POPLARS, ROW = 1855, 11.0


def plant(green: list, avenues: list, canals: list, geography: dict, water: shores.Waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water.today, buildings, seed=1892)
    rng, add = trees.rng, trees.add
    for bank, since in _canals(water):
        first = max(since, 1720) + int(rng.integers(5, 60))
        for at in np.arange(rng.uniform(0, APART), bank.length, APART):
            if rng.random() > SHARE:
                continue
            p, q = bank.interpolate(at), bank.interpolate(min(at + 1, bank.length))
            dx, dy = q.x - p.x, q.y - p.y
            length = max(np.hypot(dx, dy), 1e-6)
            # The rings of water run anticlockwise, so the land lies to their right.
            add(p.x + dy / length * QUAY, p.y - dx / length * QUAY, rng.uniform(9, 16), "round", first, place.NOW)
    for line in canals:
        for side in (-1, 1):
            for at in np.arange(4, line.length, ROW):
                p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
                dx, dy = q.x - p.x, q.y - p.y
                add(p.x - dy * 17 * side, p.y + dx * 17 * side, rng.uniform(17, 24), "round", POPLARS + int(rng.integers(0, 12)), place.NOW)
    trees.parks(green, KINDS)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(6, 14), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    _yards(geography, add, rng)
    # Woods of oak and birch on the sand in the south, few trees in the polders in the north.
    for x, y in rng.uniform((-place.HALF, -place.HALF), (place.HALF, -5900), (920, 2)):
        until = int(rng.integers(900, 1900))
        for dx, dy in rng.normal(0, 40, (int(rng.integers(4, 12)), 2)):
            add(x + dx, y + dy, rng.uniform(7, 15), "round" if rng.random() < 0.85 else "birch", 100, until)
    return trees.all()


def _yards(geography: dict, add, rng: np.random.Generator) -> None:
    """Fruit trees in the yards behind the houses inside the second wall. Planting keeps each only while no house needs its place."""
    shape = place.area(geography["growth"][5]["areas"][0])
    squares = shapely.union_all([place.area(s["area"]) for s in geography["squares"]]).buffer(6)
    for x, y in scatter(shape.difference(squares), int(shape.area / 330), rng):
        add(x, y, rng.uniform(5, 9), "round", 1300 + int(rng.integers(0, 80)), int(rng.integers(1780, 2026)))
