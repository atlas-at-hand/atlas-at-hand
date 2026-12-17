"""Trees of Bangkok: the orchards of the west bank, palms along the canals, the trees of the temples, and today's parks.

Behind the houses on the banks lay orchards of durian, mango, betel and coconut on raised beds between ditches, most of
all in Thonburi, and the canals were lined with palms. Where an orchard stood and until when is not known, so orchards
fill the `orchards` areas of the geography between their years, thinning as the city takes their ground.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.xian.trees import dry

# Round ones are mango, tamarind, rain trees and figs; palms are coconut, betel and sugar palms.
PARKS = {"round": 0.8, "palm": 0.2}
ORCHARD = {"round": 0.55, "palm": 0.45}
BANK = {"palm": 0.6, "round": 0.4}
# Square metres for each tree in an orchard, and metres between trees along a bank.
ORCHARD_SPREAD, BANK_GAP = 140, 22.0


def plant(green: list, avenues: list, geography: dict, water: shores.Waters, canals: list, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water.today, buildings, seed=1782)
    rng = trees.rng
    parks = [(shapely.prepared.prep(place.area(p["area"])), place.year(p["from"])) for p in geography["parks"]]
    for shape, dense in green:
        near = float(np.hypot(*shape.centroid.coords[0])) < 6000
        for x, y in scatter(shape, int(shape.area / (dense * (1.6 if near else 3.2))), rng):
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            made = next((year for park, year in parks if park.contains(shapely.Point(x, y))), None)
            start = made + int(rng.integers(0, 4)) if made is not None else 1950 + int(rng.integers(0, 50))
            trees.add(x, y, rng.uniform(8, 18) if kind == "round" else rng.uniform(10, 16), kind, start, place.NOW)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            trees.add(x, y, rng.uniform(8, 16), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 20)), place.NOW))
    for orchard in geography["orchards"]:
        shape, first = place.area(orchard["area"]), place.year(orchard["from"])
        last = [place.year(y) for y in orchard["to"]]
        for x, y in scatter(shape, int(shape.area / orchard.get("spread", ORCHARD_SPREAD)), rng):
            kind = rng.choice(list(ORCHARD), p=list(ORCHARD.values()))
            trees.add(x, y, rng.uniform(6, 12) if kind == "round" else rng.uniform(9, 15), kind, first + int(rng.integers(0, 60)), int(rng.integers(*last)))
    # Palms and fruit trees along the canals, until the banks were walled or built over.
    for line, start, end in canals:
        for at in np.arange(rng.uniform(0, BANK_GAP), line.length, BANK_GAP):
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            norm = max(np.hypot(dx, dy), 1e-6)
            for side in (-1, 1):
                if rng.random() < 0.35:
                    continue
                off = rng.uniform(12, 20)
                kind = rng.choice(list(BANK), p=list(BANK.values()))
                trees.add(p.x - dy / norm * off * side, p.y + dx / norm * off * side, rng.uniform(7, 14), kind, start + int(rng.integers(0, 40)), end + int(rng.integers(-15, 15)))
    # Groves around villages and farms among the fields, until the city reached them.
    for x, y in rng.uniform(-place.HALF, place.HALF, (1800, 2)):
        start, end = int(rng.integers(1350, 1850)), int(rng.integers(1950, 1995))
        for dx, dy in rng.normal(0, 35, (int(rng.integers(4, 12)), 2)):
            kind = rng.choice(list(ORCHARD), p=list(ORCHARD.values()))
            trees.add(x + dx, y + dy, rng.uniform(6, 13), kind, start, end)
    return dry(trees.all(), water.ages)
