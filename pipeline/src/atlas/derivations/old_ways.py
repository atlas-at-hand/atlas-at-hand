"""Where people probably went from place to place before the roads that the atlas has a source for, over the whole world.

No source has the old roads of most of the world, and a map without any says that there were none. The atlas therefore
estimates them, and draws them dashed. A town (`atlas.derivations.modern_roads.towns`) joins its neighbours once the land
around it is settled (`joins`), by the shortest way over the roads of today, since many of those follow far older ones.
Such a way ends when the road of today is built on its line. It gives way to a road of the Roman Empire or of Viabundus
that runs beside it in the same direction (`gaps`), because that one is known.

`compare` in modern_roads.py finds the ways, as it has the network at hand, and its step `roads` writes them as a set of their own.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from atlas.chronology import Era, from_era
from atlas.derivations.road_use import STILL, chance

# Land counts as settled once a cell of 5 minutes around it holds this many square kilometres of fields, with towns counted
# as many times over, or this part of what it held in 1800, where people lived by few fields. But never on nearly none.
FIELDS_KM2, OF_1800, LEAST_KM2 = 3.0, 0.15, 0.03
# When the atlas looks at the land. Before the first there are the peoples' own marks on the map, and no roads.
YEARS = (*range(from_era(3000, Era.BCE), 0, 250), *range(0, 1801, 100))
# The smaller of a region's towns join up to so many years after the larger ones.
LATER = 500
# How far away a known road may run in the same direction and still be the way that people took, in metres.
BESIDE = 5_000.0
# A way shorter in time than this is not worth drawing.
SHORTEST_YEARS = 15
# Years in the files of `followed` must be above 0.
ABOVE_ZERO = 5_000


def joins(places: np.ndarray, rank: np.ndarray, land: Callable[[int], np.ndarray]) -> np.ndarray:
    """The year in which each town joins the ways around it. `rank` is 0 for the largest of a region and goes to 1. `land` gives how densely the
    land around each was settled in a year. A town whose land was never settled so gets an infinite year."""
    held = np.array([land(year) for year in YEARS])
    needed = np.maximum(np.minimum(FIELDS_KM2, OF_1800 * held[-1]), LEAST_KM2)
    settled = held >= needed
    first = np.argmax(settled, axis=0)
    years, here = np.array(YEARS, float), np.arange(len(places))
    before = np.maximum(first - 1, 0)
    low, high = held[before, here], held[first, here]
    # On a line between the two looks, so that not every town of a country joins in a round year.
    part = np.where(first > 0, np.clip((needed - low) / np.maximum(high - low, 1e-9), 0, 1), chance(places))
    span = np.where(first > 0, years[first] - years[before], years[1] - years[0])
    out = np.where(first > 0, years[before], years[0]) + part * span
    out += LATER * rank
    return np.where(settled.any(axis=0), out, np.inf)


def gaps(first: float, end: float, known: tuple[int, int] | None) -> list[tuple[int, int]]:
    """The times from `first` up to `end` in which no known road ran beside a way. `known` holds the first and the last year of one."""
    if not np.isfinite(first):
        return []
    spans = [(int(first), int(end) - 1)]
    if known is not None:
        spans = [(spans[0][0], min(spans[0][1], known[0] - 1)), (max(spans[0][0], known[1] + 1), spans[0][1] if known[1] < STILL else known[1])]
    return [(a, b) for a, b in spans if b - a >= SHORTEST_YEARS]
