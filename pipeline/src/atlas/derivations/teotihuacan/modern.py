"""Today's buildings around Teotihuacan, with the years they were built.

Their outlines come from Overture Maps, whose programs drew nearly all of them from satellite pictures (hanoi/modern.py joins the
low ones outside the middle into blocks). Hardly any has a year or a height. In the old towns and villages most came in the
20th century in place of houses of adobe, and hand-drawn outlines say how far the towns reached by a few years. Elsewhere satellites
say when the ground was built on (city/built.py). Heights are the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, dice, number, started

# In the old middles of the towns most houses of today came after the first of these years and before the last.
REBUILT = (1900, 1985, 2020)
# One house there in so many is older, from the years between these.
KEPT, OLD = 0.1, (1760, 1900)


def dated(geography: dict) -> Callable[[today.Outline, int, float], Building]:
    """What makes a building from an outline of today, the year that satellites saw it and the mean height of its hectare."""
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    later = Growth(geography["later"], np.random.default_rng(1905), before=25)

    def made(row: today.Outline, seen: int, mean: float) -> Building:
        own = dice(row.name)
        if known := started(row.tags, own):
            year = known
        elif old.contains(row.middle):
            year = int(own.integers(*OLD)) if own.random() < KEPT and 60 < row.shape.area < 500 else int(own.triangular(*REBUILT))
        else:
            year = later.year(row.middle, own) or max(seen, 1960)
            # Most houses of before 1970 were of adobe, and made way for others.
            if year < 1970 and own.random() < 0.7:
                year = max(seen, int(own.integers(1972, 2015)))
        kind, height = looks(row, year, mean, own)
        return Building(row.shape, kind, height, min(year, place.NOW - 1), place.NOW, seed=int(own.integers(1, 32000)))

    return made


def looks(row: today.Outline, year: int, usual: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare. Roofs are flat."""
    use, area = row.tags["building"], row.shape.area
    # The mean counts sheds and yards too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 4) * rng.uniform(0.8, 1.35) / 2.9), 1, 5)) * 2.9 + 0.5
    if area < 70:
        height = min(height, 6.3)
    if (levels := number(row.tags.get("building:levels"))) and levels < 30:
        height = levels * 2.9 + 0.5
    if (tagged := number(row.tags.get("height"))) and 2 < tagged < 100:
        height = tagged
    if use in CHURCHES:
        return "church", float(min(6 + area**0.5 * 0.35, 18))
    if use in HALLS or area > 1300:
        return "hall", float(min(height, rng.uniform(5, 10)))
    if year < 1945:
        return "adobe", min(height, 6.3)
    # Houses that their owners built of concrete blocks and raised floor by floor, painted or left grey.
    return ("painted" if rng.random() < 0.45 else "dusty"), height
