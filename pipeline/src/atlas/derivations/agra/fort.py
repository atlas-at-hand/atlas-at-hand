"""The buildings of today inside Agra Fort, with the years they were built.

The British pulled down most of the Mughal buildings in the fort between 1803 and 1862 and put up barracks, stores
and offices (the article on Agra Fort on Wikipedia). The army still holds the northern part. The halls that stand are
landmarks, and the household's houses before 1862 are a town of fabric.py.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building

FORT = "Agra Fort"
# The large barracks went up after the British took the fort, the smaller buildings of the army later, and the
# smallest are kiosks and sheds of the museum.
LARGE, SHED = 600, 250
BUILT = (1805, 1862)
ARMY = (1862, 1946)
LATER = (1950, 2005)


def fort_of(geography: dict) -> shapely.Polygon:
    """The ground inside the walls of Agra Fort."""
    return place.area(next(t for t in geography["towns"] if t["name"] == FORT)["area"])


def british(buildings: list[Building], geography: dict, seed: int = 1803) -> list[Building]:
    """Today's buildings inside the fort: the large ones are the barracks of the 19th century, the smaller ones later."""
    fort = shapely.prepared.prep(fort_of(geography))
    rng = np.random.default_rng(seed)
    for b in buildings:
        if fort.contains(b.shape.centroid):
            area = b.shape.area
            b.start = int(rng.integers(*(BUILT if area >= LARGE else ARMY if area >= SHED else LATER)))
            b.kind = "redbrick" if area >= LARGE else b.kind
    return buildings
