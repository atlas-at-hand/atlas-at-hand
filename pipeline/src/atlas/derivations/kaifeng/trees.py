"""Trees of Kaifeng: willows along the canals of the Song, the palace gardens, today's parks, yards, and groves in the country."""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.xian.trees import dry

# Round ones are willows, elms, locusts and poplars, with pines and cypresses among them.
PARKS = {"round": 0.8, "pine": 0.2}
COUNTRY = {"round": 0.9, "pine": 0.1}
# Willows on both banks of the canals, about this many metres apart.
ROW = 14.0
# Square metres of the lanes for each tree in their yards.
YARD = 900.0


def plant(green: list, avenues: list, geography: dict, water: shores.Waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water.today, buildings, seed=960)
    rng = trees.rng
    # Fewer trees than the parks have, to keep the files small.
    trees.parks([(shape, dense * 1.8) for shape, dense in green], PARKS)
    trees.avenues(avenues)
    for entry in geography["waters"]["entries"]:
        if not entry.get("willows"):
            continue
        line, first, last = place.line(entry["points"]), place.year(entry["from"]), place.year(entry.get("to", "now"))
        for at in np.arange(ROW / 2, line.length, ROW):
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = (q.x - p.x), (q.y - p.y)
            for side in (-1, 1):
                off = (entry["width"] / 2 + 4) * side
                trees.add(p.x - dy * off, p.y + dx * off, rng.uniform(7, 12), "round", first + int(rng.integers(0, 20)), last + int(rng.integers(-10, 5)))
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            trees.add(x, y, rng.uniform(10, 18) if kind == "pine" else rng.uniform(8, 15), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 10)), place.NOW))
    # Locusts and jujubes in the yards of the lanes, until most of the low houses were rebuilt.
    for entry in geography["towns"]:
        if entry["style"] not in ("siheyuan", "banner"):
            continue
        shape, first = place.area(entry["area"]), place.year(entry["levels"][0][0])
        for x, y in scatter(shape, int(shape.area / YARD), rng):
            trees.add(x, y, rng.uniform(6, 11), "round", first + int(rng.integers(10, 60)), 1985 + int(rng.integers(0, 30)))
    # Groves in the country: around farms, graves and villages until the city reached them. The floods killed them, and
    # dry() keeps each tree on the longer side of a flood.
    for x, y in rng.uniform(-place.HALF, place.HALF, (2400, 2)):
        start, end = int(rng.integers(place.here().first, 1600)), 1960 + int(rng.integers(0, 40))
        for dx, dy in rng.normal(0, 45, (int(rng.integers(5, 16)), 2)):
            kind = rng.choice(list(COUNTRY), p=list(COUNTRY.values()))
            trees.add(x + dx, y + dy, rng.uniform(5, 13), kind, start, end)
    return dry(trees.all(), water.ages)
