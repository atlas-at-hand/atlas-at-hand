"""Trees of Petra: junipers and oaks on the heights, orchards of the high land, palms and figs of the city's garden, and those of today.

Charcoal and old travellers' reports speak of open woods on the heights, which people cut for fuel and which goats kept low. Nobody
mapped them, so they are laid out by chance in groups, and the years of each group are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.delhi.trees import dry

# Groups of trees on the ground, and the height over the sea from which rain is enough for them.
GROUPS, RAIN = 1500, 950.0


def plant(green: list, waters, buildings: list[Building], standing: list[Building], geography: dict, heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=363)
    rng = trees.rng
    trees.parks(green, {"olive": 0.5, "pine": 0.3, "round": 0.2})
    towns = shapely.union_all([place.area(t["area"]) for t in geography["towns"]]).buffer(20)
    shapely.prepare(towns)
    for x, y in rng.uniform(-place.HALF, place.HALF, (GROUPS, 2)):
        high = float(heights.at(np.array([x]), np.array([y]))[0])
        if high < RAIN and rng.random() < 0.85 or shapely.contains_xy(towns, x, y):
            continue
        first = place.here().first if rng.random() < 0.65 else int(rng.integers(600, 1100))
        cut = int(rng.integers(-900, 100)) if first < 0 and rng.random() < 0.6 else int(rng.integers(1800, 1960)) if rng.random() < 0.6 else place.NOW
        for dx, dy in rng.normal(0, 45, (int(rng.integers(3, 9)), 2)):
            trees.add(x + dx, y + dy, rng.uniform(3.5, 7), "round" if rng.random() < 0.7 else "cypress", first, cut)
    for grove in geography["groves"]:
        area, start, end = place.area(grove["area"]), place.year(grove["from"]), place.year(grove["to"])
        kinds = grove["kinds"]
        for x, y in scatter(area, int(area.area / grove["each"]), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            trees.add(x, y, rng.uniform(8, 13) if kind in ("palm", "cypress") else rng.uniform(3.5, 6.5), kind, start + int(rng.integers(0, 25)), end)
    # Olives and pines by today's houses.
    for b in standing:
        if b.kind not in ("farm", "hall") and rng.random() < 0.3:
            cx, cy = b.shape.centroid.coords[0]
            for _ in range(int(rng.integers(1, 4))):
                a, r = rng.uniform(0, 2 * np.pi), rng.uniform(9, 18)
                trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(3.5, 7), "olive" if rng.random() < 0.65 else "pine", max(b.start, 1960), place.NOW)
    return dry(trees.all(), waters)
