"""Trees of Syracuse: today's parks and avenues, the gardens in the quarries, the trees and papyrus along the Ciane, and the
olives, almonds, vines and citrus groves of the country around. Their places are drawn by chance."""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.trees import scatter
from atlas.derivations.naples.trees import HEIGHTS, WOODS, Naples

COUNTRY = {"olive": 0.5, "round": 0.4, "cypress": 0.04, "pine": 0.06}
PARKS = {"round": 0.45, "olive": 0.2, "pine": 0.15, "palm": 0.1, "cypress": 0.1}
# Before the 19th century no palm stands in a garden here.
GARDENS = {"round": 0.6, "olive": 0.3, "cypress": 0.1}


def plant(green: list, avenues: list, geography: dict, water, shores: Shores, buildings: list[Building]) -> np.ndarray:
    trees = Naples(water, buildings, shores, seed=415)
    rng = trees.rng
    trees.parks(green, PARKS)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        kinds = WOODS if garden.get("wood") else GARDENS if first < 1800 else PARKS
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            trees.add(x, y, rng.uniform(*HEIGHTS[kind]), str(kind), first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 6)), place.NOW))
    trees.country(3600, COUNTRY)
    # The oldest trees of the country stand from the first village on.
    trees.rows = [(*row[:4], place.here().first, row[5]) if row[4] < -900 else row for row in trees.rows]
    return trees.all()
