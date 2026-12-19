"""Trees of Luoyang: the rows along the streets of the Northern Wei and the Tang, the palace gardens, today's parks, and groves in the country."""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.luoyang import grid
from atlas.derivations.xian.trees import COUNTRY, PARKS, ROW, YARD, dry

# Streets as wide as this or wider had rows of trees along their ditches: elms, willows and locusts.
TREED = 40.0


def _rows(trees: Planting, streets: list, first: int, last: int) -> None:
    rng = trees.rng
    for line, width in streets:
        if width < TREED:
            continue
        for at in np.arange(ROW / 2, line.length, ROW):
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = (q.x - p.x), (q.y - p.y)
            for side in (-1, 1):
                off = (width / 2 - 5) * side
                trees.add(p.x - dy * off, p.y + dx * off, rng.uniform(8, 13), "round", first + int(rng.integers(0, 15)), last + int(rng.integers(0, 30)))


def plant(green: list, avenues: list, plan: grid.Plan, wei: list, geography: dict, water: shores.Waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water.today, buildings, seed=606)
    rng = trees.rng
    # Fewer trees than the parks have, to keep the files small.
    trees.parks([(shape, dense * 1.8) for shape, dense in green], PARKS)
    trees.avenues(avenues)
    _rows(trees, plan.streets, 610, 1127)
    _rows(trees, wei, 500, 534)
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
        start, end = (place.here().first, int(rng.integers(-900, -300))) if early else (int(rng.integers(-1000, 600)), 1960)
        for dx, dy in rng.normal(0, 45, (int(rng.integers(5, 16)), 2)):
            kind = rng.choice(list(COUNTRY), p=list(COUNTRY.values()))
            trees.add(x + dx, y + dy, rng.uniform(5, 13), kind, start, end)
    return dry(trees.all(), water.ages)
