"""Trees of Timbuktu: thorn trees and doum palms on the floodplain and among the dunes, and the gardens by the wells.

The town stands on sand, with few trees. Acacias and doum palms grow where the flood or the ground water reaches, thicker
on the floodplain than among the dunes. Today's scrub and woods are OpenStreetMap's; the trees of earlier centuries are
scattered by chance on the floodplain, fewer after the droughts of the 1970s and 1980s. The gardens by the wells south and
west of the town, with their date palms and vegetables, are drawn by hand.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.xian.trees import dry

# Round ones are acacias, balanites and neem, the palms doum and date palms.
WILD = {"round": 0.8, "palm": 0.2}
GARDENS = {"round": 0.35, "palm": 0.65}
# The droughts of 1968 to 1974 and 1983 to 1985 killed many trees on the floodplain's edge.
DROUGHT = (1972, 1990)


def plant(green: list, geography: dict, water: shores.Waters, flood: shapely.Geometry, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water.today, buildings, seed=1325)
    rng = trees.rng

    def kind(kinds: dict[str, float]) -> str:
        return str(rng.choice(list(kinds), p=list(kinds.values())))

    for shape, dense in green:
        # Fewer trees than the scrub has, to keep the files small.
        for x, y in scatter(shape, int(shape.area / (dense * 3.0)), rng):
            k = kind(WILD)
            trees.add(x, y, rng.uniform(6, 11) if k == "palm" else rng.uniform(4, 8), k, place.here().first, place.NOW)
    # Trees on the floodplain before today, many of which died in the droughts.
    shapely.prepare(flood)
    for x, y in scatter(flood, int(flood.area / 9000), rng):
        k = kind(WILD)
        end = int(rng.integers(*DROUGHT)) if rng.random() < 0.6 else place.NOW
        trees.add(x, y, rng.uniform(6, 11) if k == "palm" else rng.uniform(4, 8), k, place.here().first, end)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            k = kind(GARDENS)
            trees.add(x, y, rng.uniform(7, 13) if k == "palm" else rng.uniform(5, 9), k, first + int(rng.integers(0, 20)),
                      min(last + int(rng.integers(0, 20)), place.NOW))
    return dry(trees.all(), water.ages)
