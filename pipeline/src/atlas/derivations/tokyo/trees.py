"""Trees of Tokyo: today's parks and shrine woods, the gardens of the estates, avenues, and the woods of the plateau.

Their places are drawn by chance inside the mapped land. The trees before today are an estimate.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Broadleaved trees, and black pines in the gardens and along the shore.
KINDS = {"round": 0.8, "pine": 0.2}


def plant(green: list, avenues: list, estates: list[Building], water, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1657)
    rng = trees.rng
    trees.parks(green, KINDS)
    trees.avenues(avenues)
    # Each estate had a garden around its hall.
    for b in estates:
        if b.shape.interiors and rng.random() < 0.7:
            court = shapely.Polygon(b.shape.interiors[0])
            for x, y in scatter(court, int(court.area / 260), rng):
                kind = "pine" if rng.random() < 0.35 else "round"
                trees.add(x, y, rng.uniform(6, 13), kind, b.start + int(rng.integers(5, 20)), b.end)
    # Woods on the plateau and groves around the farms, thinning as fields and then the town spread.
    trees.country(3200, KINDS)
    return trees.all()
