"""The cloud forest around Machu Picchu, which the Inca cleared for their sites and which grew back over them.

Forest covers the slopes from the river up to about 3,500 metres, thinning above, with grass and rock higher still and
on cliffs. `clearings` in content/machu_picchu/geography.yaml are the areas kept clear, each in its years: the Inca
sites while they were lived in, the terraces the farmers cleared and the citadel since 1912. __init__.py adds today's
towns and fields and the land along the roads and the railway, each from its year. Outside them the forest stands in every year. Inside, it comes back some decades after a clearing ends, and its trees
grow out of the ruins, as the first photographs show. Each tree's place and the years it came back are drawn by chance.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import TREES, Building
from atlas.derivations.city.trees import Planting, scatter

# Square metres of forest for each tree near the middle, and far from it.
NEAR, FAR = 140.0, 900.0
NEAR_WITHIN = 2600.0
# Between these heights the forest thins out to none.
TREELINE = (3300.0, 3800.0)
# Slopes steeper than this, rise over run, are bare rock.
CLIFF = 1.6
# Years after a clearing ends before the forest stands again: shortest, most likely, longest.
REGROWTH = (15, 40, 110)


def plant(heights: ground.Ground, geography: dict, water, buildings: list[Building], green: list) -> np.ndarray:
    trees = Planting(water, buildings, seed=1911)
    rng = trees.rng
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    clearings = [(place.area(c["area"]) if "area" in c else c["shape"], place.year(c["from"]), place.year(c["to"])) for c in geography["clearings"]]
    tree = shapely.STRtree([shape for shape, _, _ in clearings])
    spots = np.vstack([scatter(window.intersection(shapely.Point(0, 0).buffer(NEAR_WITHIN)), int(np.pi * NEAR_WITHIN**2 / NEAR), rng),
                       scatter(window.difference(shapely.Point(0, 0).buffer(NEAR_WITHIN)), int((4 * place.HALF**2 - np.pi * NEAR_WITHIN**2) / FAR), rng)])
    z = heights.at(spots[:, 0], spots[:, 1])
    dx = heights.at(spots[:, 0] + 15, spots[:, 1]) - heights.at(spots[:, 0] - 15, spots[:, 1])
    dy = heights.at(spots[:, 0], spots[:, 1] + 15) - heights.at(spots[:, 0], spots[:, 1] - 15)
    steep = np.hypot(dx, dy) / 30
    keep = (rng.random(len(spots)) > (z - TREELINE[0]) / (TREELINE[1] - TREELINE[0])) & (steep < CLIFF)
    spots, z = spots[keep], z[keep]
    hits = tree.query(shapely.points(spots), predicate="within")
    inside: dict[int, list[int]] = {}
    for spot, area in hits.T.tolist():
        inside.setdefault(spot, []).append(area)
    for i, ((x, y), high) in enumerate(zip(spots.tolist(), z.tolist(), strict=True)):
        # Lower and smaller trees towards the tree line.
        tall = float(rng.uniform(8, 22) * np.clip((TREELINE[1] - high) / 1200, 0.35, 1))
        spans = sorted((clearings[a][1], clearings[a][2]) for a in inside.get(i, []))
        start = -1000
        for end in [*(cleared for cleared, _ in spans), place.NOW]:
            if end > start + 30:
                if start == -1000 or not spans:
                    trees.add(x, y, tall, "round", start, end)
                else:
                    # Over the ruins, out of reach of the check for houses, as the trees grew between their walls.
                    trees.rows.append((round(x, 1), round(y, 1), round(tall, 1), TREES["round"], start, end))
            until = next((u for c, u in spans if c == end), None)
            if until is not None:
                start = max(start, until + int(rng.triangular(*REGROWTH)))
    for shape, dense in green:
        for x, y in scatter(shape, int(shape.area / (dense * 1.5)), rng):
            trees.add(x, y, rng.uniform(6, 14), "round", 1950, place.NOW)
    return trees.all()
