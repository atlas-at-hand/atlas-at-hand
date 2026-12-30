"""Trees of Hong Kong. The island was mostly bare hills in 1841. The government planted woods from the 1870s on, people without fuel cut
most of them down during the occupation, and today's woods grew after it."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.trees import Planting, scatter

KINDS = {"round": 0.93, "scots": 0.05, "palm": 0.02}
# The share of the woods on the island that stood before the war, and of those the share that lived through it.
PLANTED, LEFT = 0.55, 0.3
# How many trees stand in the grove behind a village.
GROVE = (18, 46)


def plant(green: list, avenues: list, geography: dict, water, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1871)
    rng = trees.rng
    names, shares = list(KINDS), list(KINDS.values())
    # The harbour's shore on the island's side lies south of this line.
    island = place.area([[22.2900, 114.10], [22.2905, 114.15], [22.2860, 114.17], [22.2930, 114.20], [22.2850, 114.23], [22.2700, 114.27], [22.18, 114.27], [22.18, 114.10]])
    shapely.prepare(island)
    for shape, dense in green:
        far = float(np.hypot(*shape.centroid.coords[0]))
        for x, y in scatter(shape, int(shape.area / (dense * (2.1 if far < 5000 else 5.0))), rng):
            kind = rng.choice(names, p=shares)
            high = rng.uniform(6, 13)
            if island.contains(shapely.Point(x, y)) and rng.random() < PLANTED:
                first = int(rng.integers(1874, 1925))
                if rng.random() < LEFT:
                    trees.add(x, y, high, kind, first, place.NOW)
                    continue
                trees.add(x, y, high, "scots", first, 1944)
            trees.add(x, y, high, kind, int(rng.integers(1950, 1990)), place.NOW)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            trees.add(x, y, rng.uniform(7, 14), rng.choice(names, p=shares), first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 12)), place.NOW))
    # Every village had a grove at its back, which kept the soil and brought luck.
    for village in geography["villages"]:
        x, y = place.spot(village["at"])
        built = [place.year(year) for year, share in village["levels"] if share > 0]
        turn = rng.uniform(0, 2 * np.pi)
        for _ in range(int(rng.integers(*GROVE))):
            angle, away = turn + rng.normal(0, 0.55), village["radius"] * rng.uniform(1.05, 1.7)
            trees.add(x + away * np.cos(angle), y + away * np.sin(angle), rng.uniform(8, 15), "round", min(built) + int(rng.integers(0, 40)), max(built) + int(rng.integers(0, 15)))
    trees.country(500, {"round": 0.9, "scots": 0.1})
    return trees.all()


def dry(trees: np.ndarray, shore: Shores, airport: tuple[int, shapely.Geometry]) -> np.ndarray:
    """Trees on land won from the sea begin once the land is there, and those on the airport once it has gone."""
    trees = trees.copy()
    for made, shape in [*shore.fills, airport]:
        ground = shape.buffer(3)
        shapely.prepare(ground)
        won = shapely.contains_xy(ground, trees[:, 0], trees[:, 1])
        trees[won, 4] = np.maximum(trees[won, 4], made + 1)
    return trees[trees[:, 5] - trees[:, 4] >= 3]
