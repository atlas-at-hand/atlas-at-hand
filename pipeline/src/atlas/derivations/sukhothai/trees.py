"""Trees of Sukhothai: the forest of the western hills, the bush that grew over the empty city, groves and canal banks, and today's park.

Nobody knows where a tree stood, so each is drawn by chance: over the hills as long as the story lasts, in the areas of `regrowth` in the
geography between their years, in its `groves`, and around the villages and farms of the plain. Round crowns stand for mango, tamarind, teak and
the dry forest of the hills, palms for sugar, coconut and betel palms.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import ground, place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.xian.trees import dry

# Metres above the sea, and metres of rise in each metre, from which the ground belongs to the hills, on cells of so many metres.
FOOT, STEEP, CELL = 80.0, 0.07, 50.0
# Square metres for each tree of the forest: near the temples of the hills, and beyond.
FOREST, FAR_FOREST = 300.0, 1150.0
# The forest is thick within so many metres of this place, on the way from the city to the temples of the hills.
HILLS, THICK = (17.0150, 99.6750), 2600.0
PARKS = {"round": 0.82, "palm": 0.18}
VILLAGE = {"round": 0.55, "palm": 0.45}
BANK_GAP = 26.0


def hills(heights: ground.Ground) -> tuple[np.ndarray, np.ndarray]:
    """The middles of the cells that lie in the hills."""
    count = int(2 * place.HALF / CELL)
    x, y = ground.centres(place.HALF, count)
    level = heights.at(x.ravel(), y.ravel()).reshape(x.shape)
    high = (level > FOOT) | ((np.hypot(*np.gradient(level, CELL)) > STEEP) & (x < -5000) & (level > FOOT - 15))
    return x[high], y[high]


def plant(green: list, avenues: list, geography: dict, water: shores.Waters, canals: list, buildings: list[Building], heights: ground.Ground) -> np.ndarray:
    trees = Planting(water.today, buildings, seed=1292)
    rng = trees.rng
    first = place.here().first
    park = [(shapely.prepared.prep(place.area(p["area"])), place.year(p["from"])) for p in geography["parks"]]
    x, y = hills(heights)
    mx, my = place.spot(HILLS)
    count = rng.poisson(CELL**2 / np.where(np.hypot(x - mx, y - my) < THICK, FOREST, FAR_FOREST))
    x, y = (np.repeat(v, count) + rng.uniform(-CELL / 2, CELL / 2, int(count.sum())) for v in (x, y))
    for a, b in zip(x.tolist(), y.tolist(), strict=True):
        trees.add(a, b, rng.uniform(8, 17), "round", first, place.NOW)
    # Today's parks and woods of the map, on the plain.
    for shape, dense in green:
        for a, b in scatter(shape, int(shape.area / (dense * 2.4)), rng):
            if heights.at(a, b)[0] > FOOT:
                continue
            made = next((year for area, year in park if area.contains(shapely.Point(a, b))), None)
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            trees.add(a, b, rng.uniform(8, 16), kind, (made or 1950) + int(rng.integers(0, 12 if made else 50)), place.NOW)
    trees.avenues(avenues)
    for grove in geography["groves"]:
        shape, start, end = place.area(grove["area"]), place.year(grove["from"]), place.year(grove["to"])
        for a, b in scatter(shape, int(shape.area / grove["spread"]), rng):
            trees.add(a, b, rng.uniform(8, 14), grove["kind"], start + int(rng.integers(0, 15)), end + int(rng.integers(-20, 20)))
    for wild in geography["regrowth"]:
        shape, start, end = place.area(wild["area"]), place.year(wild["from"]), place.year(wild["to"])
        for a, b in scatter(shape, int(shape.area / wild["spread"]), rng):
            # The bush took a few decades to grow and was cleared bit by bit. One tree in five was left standing.
            left = end >= 1900 and rng.random() < 0.2
            since = start if start == first else start + int(rng.integers(10, 90))
            trees.add(a, b, rng.uniform(6, 15), "round" if rng.random() < 0.85 else "palm", since, place.NOW if left else end + int(rng.integers(-10, 25)))
    for line, start, end in canals:
        for at in np.arange(rng.uniform(0, BANK_GAP), line.length, BANK_GAP):
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            norm = max(np.hypot(dx, dy), 1e-6)
            for side in (-1, 1):
                if rng.random() < 0.4:
                    continue
                off = rng.uniform(13, 24)
                kind = "palm" if rng.random() < 0.3 else "round"
                trees.add(p.x - dy / norm * off * side, p.y + dx / norm * off * side, rng.uniform(7, 14), kind, start + int(rng.integers(0, 30)), end)
    # Fruit trees and palms of villages and farms, and sugar palms among the fields.
    for entry in geography["villages"]:
        years = [place.year(year) for year, share in entry["levels"] if share > 0]
        cx, cy = place.spot(entry["at"])
        reach = entry["radius"] * 1.25
        for dx, dy in rng.normal(0, reach / 1.6, (int(reach * reach / 420), 2)):
            trees.add(cx + dx, cy + dy, rng.uniform(6, 13), rng.choice(list(VILLAGE), p=list(VILLAGE.values())), min(years) + int(rng.integers(0, 60)), place.NOW)
    for cx, cy in rng.uniform(-place.HALF, place.HALF, (2600, 2)):
        if heights.at(cx, cy)[0] > FOOT:
            continue
        start, end = int(rng.integers(first - 80, 1700)), int(rng.integers(1950, 2015))
        for dx, dy in rng.normal(0, 42, (int(rng.integers(4, 13)), 2)):
            trees.add(cx + dx, cy + dy, rng.uniform(6, 14), rng.choice(list(VILLAGE), p=list(VILLAGE.values())), max(start, first), end)
    return dry(trees.all(), water.ages)
