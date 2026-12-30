"""Trees of Osaka: today's parks and shrine woods, avenues, and the woods and groves of the ridge and the plain.

Their places are drawn by chance inside the mapped land. The trees before today are an estimate.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting

# Broadleaved trees, and pines along the shore and at the shrines.
KINDS = {"round": 0.78, "pine": 0.22}
# The woods of the ridge and the plain stand from the first year of the map.
FIRST = -3999


def plant(green: list, late: list, avenues: list, water, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1583)
    trees.parks(green, KINDS)
    trees.avenues(avenues)
    trees.country(3400, KINDS)
    rows = trees.all()
    rows[rows[:, 4] <= -1000, 4] = FIRST
    # Parks that were town until a year got their trees then.
    for year, park in late:
        inside = shapely.contains_xy(park, rows[:, 0], rows[:, 1])
        rows[inside, 4] = np.maximum(rows[inside, 4], year)
        rows = rows[~inside | (rows[:, 5] >= place.NOW)]
    return rows
