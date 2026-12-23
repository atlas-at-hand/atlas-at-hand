"""Trees of Genoa: today's parks and avenues, the woods inside and outside the New Walls, the gardens of the villas along the
coast, and the olives, chestnuts and pines of the hills. Their places are drawn by chance."""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.trees import scatter
from atlas.derivations.naples.trees import Naples

# Broad trees such as chestnuts and holm oaks, maritime pines, olives and cypresses, and the palms of parks by the sea.
COUNTRY = {"round": 0.62, "olive": 0.2, "pine": 0.14, "cypress": 0.04}
PARKS = {"round": 0.5, "pine": 0.18, "palm": 0.14, "cypress": 0.1, "olive": 0.08}
WOODS = {"round": 0.8, "pine": 0.17, "cypress": 0.03}
TERRACES = {"olive": 0.65, "round": 0.3, "cypress": 0.05}
HEIGHTS = {"olive": (3.5, 6.5), "pine": (8, 16), "cypress": (8, 16), "round": (6, 14), "palm": (6, 12)}


def plant(green: list, avenues: list, geography: dict, water, shores: Shores, buildings: list[Building]) -> np.ndarray:
    # Like Naples: no tree stands on land won from the sea before it was land.
    trees = Naples(water, buildings, shores, seed=1850)
    rng, add = trees.rng, trees.add
    trees.parks(green, PARKS)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        kinds = {"wood": WOODS, "terraces": TERRACES}.get(garden.get("trees"), PARKS)
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            add(x, y, rng.uniform(*HEIGHTS[kind]), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 6)), place.NOW))
    trees.country(5200, COUNTRY)
    return trees.all()
