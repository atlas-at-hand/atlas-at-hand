"""The houses that the war of 2012 to 2016 destroyed in Aleppo, and their ruins.

content/aleppo/geography.yaml (`destroyed`) has areas drawn by hand along the front line and in the east of the city, each with
the share of its houses that fell. Which houses fell is a guess, but for those that OpenStreetMap maps as ruins. A ruin stands
until a year of its own, after which most lots have a new house. Years after today mean that it still stands.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.warsaw import war

# The last year on the map, how many of the cleared lots have a new house by then, and how long it took to build.
TODAY, REBUILT, TAKES = 2026, 0.7, 2
# Houses that OpenStreetMap maps as ruins outside the areas fell in one of these years and still lie as they fell.
FELL, STILL = (2012, 2016), 2040


@dataclass
class Area:
    years: tuple[int, int]
    share: float
    cleared: tuple[int, int]
    shape: object


@dataclass
class Fall:
    """What war.ruins of Warsaw reads of the end of a house."""

    year: int
    cleared: tuple[int, int]
    rubble: bool


def areas(geography: dict) -> list[Area]:
    found = [Area(tuple(e["years"]), e["share"], tuple(e["cleared"]), place.area(e["area"])) for e in geography["destroyed"]]
    for area in found:
        shapely.prepare(area.shape)
    return found


def struck(houses: list[Building], geography: dict, mapped: shapely.Geometry, seed: int = 2012) -> list[Building]:
    """The houses with the years of those that fell cut short, their ruins, and the houses built on their lots since.

    `mapped` holds the houses that the map shows as ruins today.
    """
    rng = np.random.default_rng(seed)
    found = areas(geography)
    shapely.prepare(mapped)
    out, ended, new = [], [], []
    for house in houses:
        at = house.shape.representative_point()
        area = next((a for a in found if a.shape.contains(at)), None)
        throw, sure = rng.random(), mapped.contains(at)
        first, last = area.years if area else FELL
        if house.end < place.NOW or house.start >= first or not (sure or area and throw < area.share):
            out.append(house)
            continue
        fell = int(rng.integers(first, last + 1))
        cleared = STILL if sure or area is None else int(rng.integers(area.cleared[0], area.cleared[1] + 1))
        house = replace(house, end=fell)
        out.append(house)
        ended.append((house, Fall(fell, (cleared, cleared), bool(rng.random() < 0.35))))
        if cleared + TAKES <= TODAY and rng.random() < REBUILT:
            new.append(Building(house.shape, "dusty" if rng.random() < 0.5 else "baghdadi", max(4.0, house.height * rng.uniform(0.8, 1.1)), cleared + TAKES, place.NOW, seed=house.seed))
    later = [*new, *(h for h in houses if h.start >= FELL[0])]
    ruins = [replace(r, end=place.NOW) if r.end > TODAY else r for r in war.ruins(ended, later, since=FELL[0])]
    return [*out, *new, *ruins]
