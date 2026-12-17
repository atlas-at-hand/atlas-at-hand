"""Trees of Cusco: the eucalyptus that covers the hills since the late 19th century, today's parks, the gardens of the
Inca and the convents, and the few native trees of the valley, molle and queuña, in its ravines and by its fields."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.cusco import rivers

# Eucalyptus is tall and narrow, and drawn as cypresses. The round ones are molle, alder and, in the parks, pines and cedars.
WOODS = {"cypress": 0.75, "round": 0.2, "pine": 0.05}
PARKS = {"round": 0.6, "pine": 0.2, "cypress": 0.2}
# The first eucalyptus plantations around the city.
EUCALYPTUS = 1885


def plant(green: list, geography: dict, waters, buildings: list[Building], heights) -> np.ndarray:
    water = waters.today
    trees = Planting(shapely.union_all([water, waters.before(rivers.CHANNELLED)]), buildings, seed=1534)
    rng = trees.rng
    for shape, dense in green:
        woods = dense >= 230
        kinds = WOODS if woods else PARKS
        for x, y in scatter(shape, int(shape.area / (dense * (0.8 if woods else 1.4))), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            tall = rng.uniform(14, 26) if kind == "cypress" else rng.uniform(7, 13)
            first = EUCALYPTUS + int(rng.integers(0, 90)) if woods else 1900 + int(rng.integers(0, 70))
            trees.add(x, y, tall, kind, first, place.NOW)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            trees.add(x, y, rng.uniform(6, 12), "round", first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 20)), place.NOW))
    native(trees, heights)
    banks(trees, geography, waters)
    return trees.all()


def banks(trees: Planting, geography: dict, waters) -> None:
    """Alders and willows along the streams, before their channels of stone, and along the Huatanay below the city: its
    winding bed until it was channelled, and its channel since."""
    rng = trees.rng
    lines = [(place.line(c["points"]), c["width"], place.year(c["from"]), place.year(c["to"])) for c in geography["rivers"] if c.get("natural")]
    old = rivers.winding(waters.today)
    lines += [(line, 1.0, -1000, rivers.CHANNELLED) for line in shapely.get_parts(shapely.boundary(old)) if line.length > 400]
    lines += [(line, 1.0, rivers.CHANNELLED + 10, place.NOW) for line in shapely.get_parts(shapely.boundary(waters.today)) if line.length > 400]
    for line, width, start, end in lines:
        for at in np.arange(rng.uniform(0, 9), line.length, 9.0):
            if rng.random() < 0.35:
                continue
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            norm = max(float(np.hypot(dx, dy)), 1e-6)
            side = rng.choice([-1, 1]) * (width / 2 + rng.uniform(2, 7))
            trees.add(p.x - dy / norm * side, p.y + dx / norm * side, rng.uniform(6, 12), "round", start + int(rng.integers(0, 40)), min(end, place.NOW))


def native(trees: Planting, heights, count: int = 1800) -> None:
    """Small groups of molle and queuña in the valley and on the lower slopes, fewer as fields and fuel took them."""
    rng = trees.rng
    spots = rng.uniform(-place.HALF, place.HALF, (count, 2))
    ground = heights.at(spots[:, 0], spots[:, 1])
    for (x, y), z in zip(spots, ground, strict=True):
        # Above about 3,900 metres only grass grows.
        if z > 3900:
            continue
        early = rng.random() < 0.5
        for dx, dy in rng.normal(0, 22, (int(rng.integers(3, 10)), 2)):
            start, end = (-1000, int(rng.integers(1300, 1900))) if early else (int(rng.integers(-900, 1600)), int(rng.integers(1900, 2030)))
            trees.add(x + dx, y + dy, rng.uniform(4, 8), "round", start, min(end, place.NOW))
