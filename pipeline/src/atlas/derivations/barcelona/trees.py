"""Trees of Barcelona: today's parks and avenues with the planes of the Eixample, the pines and holm oaks of Collserola and Montjuïc, the
orchards of the Raval and along the Rec Comtal, and the vines, olives and carobs of the plain. Their places are drawn by chance."""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.trees import scatter
from atlas.derivations.naples.trees import Naples

COUNTRY = {"round": 0.5, "olive": 0.28, "pine": 0.18, "cypress": 0.04}
PARKS = {"round": 0.58, "pine": 0.18, "palm": 0.16, "cypress": 0.04, "olive": 0.04}
WOODS = {"pine": 0.55, "round": 0.42, "cypress": 0.03}
ORCHARDS = {"olive": 0.35, "round": 0.65}
HEIGHTS = {"olive": (3.5, 6), "pine": (8, 16), "cypress": (8, 15), "round": (5, 12), "palm": (7, 14)}


def plant(green: list, avenues: list, geography: dict, water, shores: Shores, buildings: list[Building]) -> np.ndarray:
    # Like Naples: no tree stands on land won from the sea before it was land.
    trees = Naples(water, buildings, shores, seed=1859)
    rng, add = trees.rng, trees.add
    # Closed woods are the hills', which had trees in every age. The rest are parks.
    trees.parks([g for g in green if g[1] > 230], PARKS)
    for shape, dense in green:
        if dense > 230:
            continue
        for x, y in scatter(shape, int(shape.area / (dense * 2.4)), rng):
            kind = str(rng.choice(list(WOODS), p=list(WOODS.values())))
            add(x, y, rng.uniform(*HEIGHTS[kind]), kind, place.here().first if rng.random() < 0.35 else int(rng.integers(1890, 1960)), place.NOW)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        kinds = {"wood": WOODS, "orchard": ORCHARDS}.get(garden.get("trees"), PARKS)
        for x, y in scatter(shape, int(shape.area / garden["spread"]), rng):
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            add(x, y, rng.uniform(*HEIGHTS[kind]), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 6)), place.NOW))
    trees.country(3600, COUNTRY)
    return trees.all()
