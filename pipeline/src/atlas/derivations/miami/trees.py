"""The trees of Miami: the woods, mangroves and marsh before the city, and its parks, palms and yards.

The city stands on a ridge of limestone a few metres high between the bay and the Everglades. On it grew slash pine over
palmetto, with hammocks of broad-leaved trees by the river and the bay; behind it lay the marsh with its tree islands,
and mangroves lined the bay and covered the keys. Here the height of today's ground says which of them grew where. They
end when the city reaches their block, or where it never did, still stand. Their places are drawn by chance.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.city.trees import Planting, scatter

PARKS = {"round": 0.62, "palm": 0.26, "pine": 0.12}
# Square metres of a block per yard tree, within 6 km of the middle, within 9 km and further out.
YARDS = (900, 1700, 3000)
# Square metres per tree of the pine woods, the mangroves, the hammocks and the marsh's tree islands.
PINES, MANGROVES, HAMMOCKS, MARSH = 2300, 900, 420, 26_000
# Metres above the sea from which the ridge carried pines, and metres from the shore that mangroves reached.
RIDGE, SHORE = 1.9, 260
# West of this many metres from the middle, low ground was the Everglades.
GLADES = -6500


def plant(green: list, geography: dict, waters: Waters, buildings: list[Building], blocks: list[shapely.Polygon], reached: np.ndarray,
          avenues: list[tuple[shapely.LineString, int]], heights: ground.Ground) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1896)
    rng, add = trees.rng, trees.add
    trees.parks(green, PARKS)
    wild(trees, geography, waters, blocks, reached, heights)
    for line, start in avenues:
        for at in np.arange(6, line.length, 17.0):
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            for side in (-1, 1):
                add(p.x - dy * 9 * side, p.y + dx * 9 * side, rng.uniform(10, 18), "palm", start + int(rng.integers(0, 8)), place.NOW)
    for block, year in zip(blocks, reached.tolist(), strict=True):
        if not year:
            continue
        middle = block.representative_point()
        far = max(abs(middle.x), abs(middle.y))
        spread = YARDS[0] if far < 6000 else YARDS[1] if far < 9000 else YARDS[2]
        for x, y in scatter(block, max(1, round(block.area / spread)), rng):
            add(x, y, rng.uniform(6, 13), "palm" if rng.random() < 0.35 else "round", year + int(rng.integers(5, 28)), place.NOW)
    return _on_land(trees.all(), waters)


def wild(trees: Planting, geography: dict, waters: Waters, blocks: list[shapely.Polygon], reached: np.ndarray, heights: ground.Ground) -> None:
    """What grew before the city."""
    rng, add = trees.rng, trees.add
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    first = waters.before(place.here().first)
    land = window.difference(first)
    tree = shapely.STRtree(blocks)

    def ends(x: np.ndarray, y: np.ndarray, early: int = 0) -> np.ndarray:
        """The year each place was cleared: a little before the city reached its block, else now."""
        out = np.full(len(x), place.NOW)
        spot, block = tree.query(shapely.points(x, y), predicate="within")
        years = reached[block]
        out[spot[years > 0]] = years[years > 0] - rng.integers(early, early + 9, int((years > 0).sum()))
        return out

    begun = place.here().first - 200
    bay = first.buffer(SHORE).difference(first)
    shapely.prepare(bay)
    hammocks = [(place.area(h["area"]), place.year(h["until"])) for h in geography["hammocks"]]
    closed = prep(shapely.union_all([shape for shape, _ in hammocks]))
    # Slash pines on the ridge, and in the marsh islands of broad-leaved trees.
    spots = scatter(land, int(land.area / PINES), rng)
    high = heights.at(spots[:, 0], spots[:, 1])
    last = ends(spots[:, 0], spots[:, 1])
    shore = shapely.contains_xy(bay, spots[:, 0], spots[:, 1])
    for (x, y), z, end, near in zip(spots.tolist(), high.tolist(), last.tolist(), shore.tolist(), strict=True):
        if closed.contains(shapely.Point(x, y)):
            continue
        if z >= RIDGE and x < 7000:
            add(x, y, rng.uniform(13, 22), "pine", begun, end if end < place.NOW or rng.random() < 0.03 else int(rng.integers(1915, 1960)))
        elif not near and rng.random() < PINES / MARSH * (1 if x < GLADES else 2.5):
            add(x, y, rng.uniform(5, 10), "round", begun, end if end < place.NOW else int(rng.integers(1920, 1965)))
    # Mangroves along the bay, on its keys and the inner side of the beach, and palms along the ocean.
    low = bay.intersection(land)
    spots = scatter(low, int(low.area / MANGROVES), rng)
    high = heights.at(spots[:, 0], spots[:, 1])
    last = ends(spots[:, 0], spots[:, 1], early=2)
    ocean = shapely.box(place.HALF * 0.9, -place.HALF, place.HALF, place.HALF).union(shapely.box(7400, -1500, place.HALF, place.HALF))
    for (x, y), z, end in zip(spots.tolist(), high.tolist(), last.tolist(), strict=True):
        away = ocean.distance(shapely.Point(x, y))
        if z < 1.8 or x > 3000:
            kind = "palm" if away < 500 and rng.random() < 0.8 else "round"
            add(x, y, rng.uniform(4, 9), kind, begun, end if end < place.NOW or rng.random() < 0.35 else int(rng.integers(1905, 1945)))
    for shape, until in hammocks:
        for x, y in scatter(shape, int(shape.area / HAMMOCKS), rng):
            add(x, y, rng.uniform(9, 17), "round" if rng.random() < 0.9 else "palm", begun, until + int(rng.integers(-6, 14)) if until < place.NOW else until)


def _on_land(rows: np.ndarray, waters: Waters) -> np.ndarray:
    """Without the years in which a tree's place was water."""
    points = shapely.points(rows[:, 0], rows[:, 1])
    rows = rows.copy()
    for until, shape in waters.ages:
        if until == place.NOW:
            continue
        shapely.prepare(shape)
        wet = shapely.contains(shape, points)
        rows[wet, 4] = np.maximum(rows[wet, 4], until + 3)
    return rows[rows[:, 5] - rows[:, 4] >= 5]
