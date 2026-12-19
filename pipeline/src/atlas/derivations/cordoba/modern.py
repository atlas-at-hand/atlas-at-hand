"""The looks of today's buildings of Córdoba, which madrid/modern.py reads from the cadastre with their years and floors.

The old town's houses are whitewashed around a patio under roofs of curved red tiles, and so are many of the low houses
of the 20th century's suburbs. Blocks of bare brick housed the newcomers of the 1950s to 1970s, and later blocks are
plastered white or cream.
"""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.madrid.modern import FLOOR, OLD_FLOOR, TOP, House

TILES = 0.5


def look(house: House, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height in metres, and the pitch of its roof or 0 for a flat one."""
    year, use, floors, area = house.start, house.tags.get("building", "yes"), house.floors, house.shape.area
    storey = OLD_FLOOR if year < 1940 else FLOOR
    height = floors * storey + TOP
    if use in today.CHURCHES:
        return "church", max(height, 10.0), 0.9
    if use in ("industrial", "warehouse", "hangar", "greenhouse", "train_station", "parking", "farm_auxiliary") or house.use == "3_industrial":
        return "hall", min(height, 9.0) if floors <= 2 else height, 0.0
    home = use in today.HOUSES or (house.use == "1_residential" and floors <= 3 and area < 400)
    if year < 1900:
        # Whitewashed houses around a patio, and a few palaces and houses of the 19th century plastered in ochre.
        return ("whitewashed" if rng.random() < 0.8 else "plastered"), height, TILES
    if year < 1950:
        if home or floors <= 2:
            return ("whitewashed" if rng.random() < 0.7 else "villa"), height, TILES
        return ("plastered" if rng.random() < 0.6 else "umbertine"), height, TILES if rng.random() < 0.5 else 0.0
    if home:
        return ("whitewashed" if rng.random() < 0.55 else "villa" if rng.random() < 0.6 else "semi"), height, TILES if rng.random() < 0.8 else 0.0
    if year < 1980:
        # The blocks of bare brick of the Sector Sur, Levante and the Fuensanta.
        if floors <= 6 or rng.random() < 0.5:
            return ("redbrick" if rng.random() < 0.65 else "council"), height, 0.0
        return "slab", height, 0.0
    if house.use in ("4_1_office", "4_2_retail") and rng.random() < 0.4:
        return "glass", height, 0.0
    return ("flats" if rng.random() < 0.7 else "redbrick" if rng.random() < 0.5 else "slab"), height, 0.0


def buildings(found: list[House]) -> list[Building]:
    """Everything that stands today."""
    out = []
    for house in found:
        rng = today.dice(house.name + "look")
        kind, height, pitch = look(house, rng)
        seed = int(rng.integers(1, 32000))
        building = Building(house.shape, kind, height, house.start, place.NOW, seed=seed)
        if pitch:
            building = roofed(building, pitch)
            building.height = max(building.height - building.rise * 0.6, 2.6)
        out.append(building)
        for shape, floors in house.lower:
            low = (OLD_FLOOR if house.start < 1940 else FLOOR) * floors + 0.6
            out.append(Building(shape, "hall" if kind not in ("whitewashed", "plastered", "villa", "semi") else kind, low, house.start, place.NOW, seed=seed))
    return out
