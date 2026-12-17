"""Trees of Xi'an: the locusts and elms along the streets of the Tang, the palace parks, today's parks, and groves in the country."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.xian import grid

# Round ones are locusts, elms, willows and poplars, with pines and cypresses among them.
PARKS = {"round": 0.75, "pine": 0.25}
COUNTRY = {"round": 0.85, "pine": 0.15}
# The streets of the Tang city were planted with rows of locust trees, about this many metres apart.
ROW = 16.0
# Square metres of the lanes for each tree in their yards.
YARD = 900.0


def plant(green: list, avenues: list, plan: grid.Plan, geography: dict, water: shores.Waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water.today, buildings, seed=618)
    rng = trees.rng
    # Fewer trees than the parks have, to keep the files small.
    trees.parks([(shape, dense * 1.8) for shape, dense in green], PARKS)
    trees.avenues(avenues)
    for line, width in plan.streets:
        if width < grid.BETWEEN:
            continue
        for at in np.arange(ROW / 2, line.length, ROW):
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = (q.x - p.x), (q.y - p.y)
            # Inside the ditches along each side.
            for side in (-1, 1):
                off = (width / 2 - 5) * side
                trees.add(p.x - dy * off, p.y + dx * off, rng.uniform(8, 13), "round", 590 + int(rng.integers(0, 30)), 904 + int(rng.integers(0, 30)))
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            trees.add(x, y, rng.uniform(10, 18) if kind == "pine" else rng.uniform(8, 15), kind, first + int(rng.integers(0, 30)), min(last + int(rng.integers(0, 40)), place.NOW))
    # Locusts and jujubes in the yards of the lanes, until most of the low houses were rebuilt.
    for entry in geography["towns"]:
        if entry["style"] not in ("siheyuan", "banner"):
            continue
        shape, first = place.area(entry["area"]), place.year(entry["levels"][0][0])
        for x, y in scatter(shape, int(shape.area / YARD), rng):
            trees.add(x, y, rng.uniform(6, 11), "round", first + int(rng.integers(10, 60)), 1985 + int(rng.integers(0, 30)))
    # Groves in the country: thick before there were fields, then around farms and graves until the city reached them.
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (2600, 2))):
        early = i % 3 == 0
        start, end = (place.here().first, int(rng.integers(-3000, -500))) if early else (int(rng.integers(-2000, 600)), 1960)
        for dx, dy in rng.normal(0, 45, (int(rng.integers(5, 16)), 2)):
            kind = rng.choice(list(COUNTRY), p=list(COUNTRY.values()))
            trees.add(x + dx, y + dy, rng.uniform(5, 13), kind, start, end)
    return dry(trees.all(), water.ages)


def dry(rows: np.ndarray, ages: list) -> np.ndarray:
    """Each tree in the longest part of its years in which its place was not under the water of the time."""
    x, y, start, end = rows[:, 0], rows[:, 1], rows[:, 4].copy(), rows[:, 5].copy()
    last = place.here().first - 1
    wet = []
    for until, shape in ages:
        wet.append((last + 1, until, shapely.contains_xy(shape, x, y)))
        last = until
    for first, until, inside in wet:
        # Water from `first` to `until`: a tree keeps the longer side of it.
        hit = inside & (start <= until) & (end > first)
        before, after = first - start, end - (until + 1)
        start = np.where(hit & (after >= before), until + 1, start)
        end = np.where(hit & (after < before), first, end)
    keep = end - start >= 10
    out = rows.copy()
    out[:, 4], out[:, 5] = start, end
    return out[keep]
