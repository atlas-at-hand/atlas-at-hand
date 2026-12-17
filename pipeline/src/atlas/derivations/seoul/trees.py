"""Trees of Seoul: pines and oaks on the mountains, willows by the water, the gardens of the palaces, and today's parks.

Under the Joseon the four mountains around Hanyang were kept wooded by law, while the hills farther out were cut for
firewood. Photographs of about 1900 to 1950 show many of them bare, until they were planted again from the 1960s on.
Which hill was bare in which year is not known, so the woods of today outside the protected mountains are missing from
`BARE` on, until a year between `PLANTED`.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.xian.trees import dry

# Round ones are oaks, zelkovas, ginkgoes and willows. The Korean red pine grows on the ridges.
PARKS = {"round": 0.65, "pine": 0.35}
MOUNTAINS = {"round": 0.45, "pine": 0.55}
COUNTRY = {"round": 0.7, "pine": 0.3}
BARE, PLANTED = (1880, 1930), (1965, 1990)
# Square metres for each tree in the yards of a quarter of houses, and among the halls of a palace.
YARD_TREES = {"hanok": 700, "palace": 900}


def plant(green: list, avenues: list, geography: dict, water: shores.Waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water.today, buildings, seed=1394)
    rng = trees.rng
    kept = shapely.prepared.prep(shapely.union_all([place.area(a) for a in geography["protected"]]))
    # Parks made on ground without trees: their trees come in the park's year, give or take a few.
    parks = [(shapely.prepared.prep(place.area(p["area"])), place.year(p["from"])) for p in geography["parks"]]
    for shape, dense in green:
        near = float(np.hypot(*shape.centroid.coords[0])) < 6000
        wood = dense <= 230
        kinds = MOUNTAINS if wood else PARKS
        # Fewer trees than the woods have, to keep the files small.
        for x, y in scatter(shape, int(shape.area / (dense * (1.8 if near else 3.6))), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            tall = rng.uniform(10, 17) if kind == "pine" else rng.uniform(8, 15)
            made = next((year for park, year in parks if park.contains(shapely.Point(x, y))), None)
            if made is not None:
                trees.add(x, y, tall, kind, made + int(rng.integers(0, 4)), place.NOW)
            elif not wood:
                trees.add(x, y, tall, kind, 1960 + int(rng.integers(0, 40)), place.NOW)
            elif kept.contains(shapely.Point(x, y)):
                trees.add(x, y, tall, kind, place.here().first, place.NOW)
            else:
                trees.add(x, y, tall, kind, place.here().first, int(rng.integers(*BARE)))
                trees.add(x, y, tall * 0.8, kind, int(rng.integers(*PLANTED)), place.NOW)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            trees.add(x, y, rng.uniform(10, 18) if kind == "pine" else rng.uniform(8, 15), kind, first + int(rng.integers(0, 30)), min(last + int(rng.integers(0, 40)), place.NOW))
    # A tree or two in the yards of the houses of Hanyang, fewer near Jongno, until the yards were built over.
    for town in geography["towns"]:
        if town.get("style", "hanok") not in ("hanok", "palace") or not any(share for _, share in town["levels"]):
            continue
        shape, first = place.area(town["area"]), place.year(town["levels"][0][0])
        for x, y in scatter(shape, int(shape.area / YARD_TREES[town.get("style", "hanok")]), rng):
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            trees.add(x, y, rng.uniform(6, 12), kind, first + int(rng.integers(5, 60)), int(rng.integers(1940, 1975)))
    # Groves in the country: thick before there were fields, then around villages and graves until the city reached them.
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (2400, 2))):
        early = i % 3 == 0
        start, end = (place.here().first, int(rng.integers(-1500, 300))) if early else (int(rng.integers(-500, 1400)), 1965)
        for dx, dy in rng.normal(0, 45, (int(rng.integers(5, 16)), 2)):
            kind = rng.choice(list(COUNTRY), p=list(COUNTRY.values()))
            trees.add(x + dx, y + dy, rng.uniform(5, 13), kind, start, end)
    return dry(trees.all(), water.ages)
