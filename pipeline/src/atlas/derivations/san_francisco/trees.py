"""The trees around the Golden Gate.

Wind and sand kept the west of the peninsula bare: dunes with lupine and scrub, and grass on the hills. Live oaks and
willows grew in the sheltered valleys, by the mission's creek and on the hills across the strait and the bay. The groves of
today were planted: Golden Gate Park from the 1870s, the Presidio from the 1880s and the parks and streets after them. The
places of the trees are drawn by chance.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.miami.trees import _on_land

# What was planted: eucalyptus and other broad crowns, Monterey cypress and Monterey pine.
PLANTED = {"round": 0.5, "cypress": 0.22, "pine": 0.28}
# Square metres per live oak in a valley, and of open country per bush or lone oak.
VALLEY, OPEN = 900, 26_000
# Metres of block per tree in yards and streets, within 6 km of the middle, within 9 km and further out.
YARDS = (2600, 3200, 5200)
# San Francisco's parks lie south of the strait and west of the bay.
CITY = (-8600, 5600, -9200, 3200)


def plant(green: list, geography: dict, waters: Waters, buildings: list[Building], blocks: list[shapely.Polygon], reached: np.ndarray, heights: ground.Ground) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1870)
    rng, add = trees.rng, trees.add
    woods = [(place.area(w["area"]), place.year(w["from"]), place.year(w["to"]), w["spread"]) for w in geography["woods"]]
    for shape, dense in green:
        middle = shape.centroid
        x0, x1, y0, y1 = CITY
        city = x0 < middle.x < x1 and y0 < middle.y < y1
        near = float(np.hypot(middle.x, middle.y)) < 6000
        # The hills across the strait are mostly grass and scrub, with woods where the map says wood.
        spread = (dense if near else dense * 2.0) if city else dense * (2.6 if dense < 300 else 9.0)
        for x, y in scatter(shape, int(shape.area / spread), rng):
            if city:
                kind = str(rng.choice(list(PLANTED), p=list(PLANTED.values())))
                add(x, y, rng.uniform(8, 20), kind, 1874 + int(rng.integers(0, 40)), place.NOW)
            else:
                add(x, y, rng.uniform(5, 13), "round", place.here().first - 200 if rng.random() < 0.6 else 1885 + int(rng.integers(0, 60)), place.NOW)
    for shape, start, end, spread in woods:
        for x, y in scatter(shape, int(shape.area / spread), rng):
            add(x, y, rng.uniform(12, 24), "round" if rng.random() < 0.6 else "cypress" if rng.random() < 0.5 else "pine", start + int(rng.integers(0, 25)),
                end if end == place.NOW else end + int(rng.integers(-15, 15)))
    _wild(trees, geography, waters, blocks, reached, heights)
    for block, year in zip(blocks, reached.tolist(), strict=True):
        if not year:
            continue
        middle = block.representative_point()
        far = max(abs(middle.x), abs(middle.y))
        spread = YARDS[0] if far < 6000 else YARDS[1] if far < 9000 else YARDS[2]
        for x, y in scatter(block, round(block.area / spread + rng.uniform(-0.4, 0.4)), rng):
            add(x, y, rng.uniform(5, 11), "round" if rng.random() < 0.85 else "palm", max(year, 1890) + int(rng.integers(10, 60)), place.NOW)
    return _on_land(trees.all(), waters)


def _wild(trees: Planting, geography: dict, waters: Waters, blocks: list[shapely.Polygon], reached: np.ndarray, heights: ground.Ground) -> None:
    """Live oaks and willows before the city: thick in the valleys the geography names, and thin on the hills."""
    rng, begun = trees.rng, place.here().first - 200
    land = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF).difference(waters.before(1849))
    tree = shapely.STRtree(blocks)

    def ends(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """A little before the city reached each place's block, or in the years of the town's hunger for firewood."""
        out = rng.integers(1850, 1905, len(x))
        spot, block = tree.query(shapely.points(x, y), predicate="within")
        years = reached[block]
        out[spot[years > 0]] = np.minimum(out[spot[years > 0]], years[years > 0] - 1)
        return out

    for entry in geography["valleys"]:
        shape = place.area(entry["area"]).intersection(land)
        spots = scatter(shape, int(shape.area / entry.get("spread", VALLEY)), rng)
        for (x, y), end in zip(spots.tolist(), ends(spots[:, 0], spots[:, 1]).tolist(), strict=True):
            trees.add(x, y, rng.uniform(4, 9), "round", begun, end)
    spots = scatter(land, int(land.area / OPEN), rng)
    dunes = place.area(geography["zones"]["dunes"])
    shapely.prepare(dunes)
    bare = shapely.contains_xy(dunes, spots[:, 0], spots[:, 1])
    for (x, y), end, sand in zip(spots.tolist(), ends(spots[:, 0], spots[:, 1]).tolist(), bare.tolist(), strict=True):
        if not sand:
            trees.add(x, y, rng.uniform(3, 7), "round", begun, end)
