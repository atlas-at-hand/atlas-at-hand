"""The palace in the Red Fort: its ranges of rooms before 1857, and the buildings that the British put up after it.

content/delhi/geography.yaml holds the courts and gardens (`squares`, `gardens`) and the ranges (`palace`), traced
from a plan of the palace before 1857. The halls that stand are landmarks, and the household's quarters are a town
of fabric.py.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building

FORT = "The Red Fort"
# Red sandstone arcades, and rooms of white plaster and marble.
LOOKS = {"red": "redbrick", "white": "khedival"}
# The British pulled down most of the palace after the siege, and built barracks, stores and offices in its place.
CLEARED = 1858
BUILT = (1859, 1866)
# The army stayed in the fort until 2003 and added smaller barracks, stores and quarters. The smallest of today's
# buildings are kiosks, offices and sheds of the museums.
LARGE, SHED = 600, 250
ARMY = (1866, 1946)
LATER = (1950, 2005)


def ranges(geography: dict, seed: int = 1648) -> list[Building]:
    """The ranges of rooms around the courts, each with the years it stood."""
    rng = np.random.default_rng(seed)
    out = []
    for entry in geography["palace"]:
        start, end = place.year(entry.get("from", 1648)), place.year(entry.get("to", CLEARED))
        out.append(Building(place.area(entry["area"]), LOOKS[entry["look"]], float(entry["height"]), start, end, seed=int(rng.integers(1, 32000))))
    return out


def land(geography: dict) -> list[tuple]:
    """The ground of the ranges with their years, on which no house of the household stood."""
    return [(place.area(e["area"]), place.year(e.get("from", 1648)), place.year(e.get("to", CLEARED))) for e in geography["palace"]]


def fort_of(geography: dict) -> shapely.Polygon:
    """The ground inside the walls of the Red Fort."""
    return place.area(next(t for t in geography["towns"] if t["name"] == FORT)["area"])


def british(buildings: list[Building], geography: dict, seed: int = 1858) -> list[Building]:
    """Today's buildings inside the fort: the large ones are the barracks and stores of the 1860s, the smaller ones later."""
    fort = shapely.prepared.prep(fort_of(geography))
    rng = np.random.default_rng(seed)
    for b in buildings:
        if fort.contains(b.shape.centroid):
            area = b.shape.area
            b.start = int(rng.integers(*(BUILT if area >= LARGE else ARMY if area >= SHED else LATER)))
    return buildings
