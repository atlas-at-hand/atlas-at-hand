"""The houses of Bagan, of which nobody knows each before our time, so they are estimates (hanoi/fabric.py lays the old ones out).

The royal city was one of wood and bamboo, and only what was given to religion was built to last. Kings and rich families lived in halls of
teak, everyone else in a house of bamboo on posts under thatch, in a yard of its own. The villages of today stood much the same until the
1960s, and part of their houses still have walls of woven bamboo.
"""

from __future__ import annotations

import numpy as np
import shapely
import shapely.affinity

from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import dice, number
from atlas.derivations.hanoi.fabric import _placed
from atlas.derivations.kyoto.fabric import inner

# The people of Old Bagan moved to New Bagan in this year.
MOVED = 1990
# Most houses of today's villages were built between these years, most of them around the middle one.
BUILT = (1960, 2006, 2024)
# Square metres of the largest hall of teak, and the most floors a house of today has here.
HALL, FLOORS = 420.0, 5


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "teak":
        # Halls of teak in fenced yards, and houses of bamboo for those who served in them.
        if throw < 0.6:
            hall = _placed(inner(shape, rng.uniform(0.14, 0.28), long=rng.uniform(1.5, 2.4)), shape, rng)
            if hall.area > HALL:
                # A large lot is a yard with several roofs less than one hall as wide as a temple.
                hall = shapely.affinity.scale(hall, (HALL / hall.area) ** 0.5, (HALL / hall.area) ** 0.5)
            return roofed(Building(hall, "itaya", rng.uniform(4.5, 7), start, end, seed=seed, paved=False), 0.8)
        return roofed(Building(_placed(inner(shape, 0.1, long=1.5), shape, rng), "kayabuki", rng.uniform(3.4, 4.6), start, end, seed=seed, paved=False), 0.85)
    if style == "bamboo":
        return roofed(Building(_placed(inner(shape, rng.uniform(0.13, 0.2), long=1.5), shape, rng), "kayabuki", rng.uniform(3.2, 4.6), start, end, seed=seed, paved=False), 0.85)
    raise ValueError(f"no house of style {style}")


def dated(row: today.Outline, seen: int, mean: float) -> Building:
    """A building of today from its outline: when satellites first saw houses there, and what it looks like."""
    own = dice(row.name)
    area, throw, seed = row.shape.area, own.random(), int(own.integers(1, 32000))
    year = max(seen, int(own.triangular(*BUILT)))
    x, y = row.middle.x, row.middle.y
    # The town, New Bagan and the hotels are built of brick and concrete more often than the villages.
    town = (x - 3700) ** 2 + (y - 3500) ** 2 < 1500**2 or (-1900 < x < 800 and -4300 < y < -2900)
    if -1900 < x < 800 and -4300 < y < -2950:
        # Fields until the people of Old Bagan came. They had to build at once, so about half of the houses are from that year.
        year = MOVED if own.random() < 0.45 else max(year, int(own.triangular(MOVED, MOVED + 3, 2023)))
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    height = levels * 3.3 + 0.6 if levels and levels <= FLOORS else tagged if tagged and 2 < tagged < FLOORS * 3.6 else 0.0
    if row.tags.get("building") == "hotel" or area > 420:
        # Hotels, schools and halls of monasteries under tiles or iron sheets.
        return roofed(Building(row.shape, "villa" if throw < 0.6 else "plastered", height or own.choice([4.4, 7.4]), year, place.NOW, seed=seed), 0.5)
    if area < 28 or throw < (0.18 if town else 0.45):
        return roofed(Building(row.shape, "kayabuki", height or own.uniform(3, 4.2), year, place.NOW, seed=seed, paved=False), 0.75)
    if throw < (0.62 if town else 0.75):
        return roofed(Building(row.shape, "plastered", height or own.choice([3.8, 6.8], p=[0.6, 0.4]), year, place.NOW, seed=seed), 0.5)
    return Building(row.shape, "painted", height or own.choice([4.0, 7.2], p=[0.45, 0.55]), max(year, 1988), place.NOW, seed=seed)
