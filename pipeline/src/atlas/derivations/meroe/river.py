"""The Nile at Meroë in the bed of each age, with the basins of the reservoirs.

A plan of 1910 has the river closer to the city than it runs today, and an article of 2015 (Pawel Wolf, Sudan & Nubia 19) finds that
the eastern bank stayed where it was until the land before Meroë grew in the later 20th century. So that stretch of today's river is
taken out and an older bed drawn by hand in its place. What the river did before 1900 is not known well enough to draw. The
lines are estimates, and so are the years.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.river import course
from atlas.derivations.baghdad.river import today
from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters

__all__ = ["bed", "today", "waters"]


def bed(age: dict, river: BaseGeometry, between: list[float]) -> BaseGeometry:
    """The river of an age: today's, but for the stretch between two latitudes, where its arms are drawn by hand."""
    south, north = (place.spot([lat, place.here().lon])[1] for lat in between)
    rest = river.difference(shapely.box(-place.HALF, south, 0, north))
    arms = [rough(course(arm), 7.0, 380) for arm in age["arms"]]
    return shapely.union_all([rest, *arms]).buffer(30).buffer(-30)


def waters(geography: dict, river: BaseGeometry, whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which the river moved or a reservoir came or went."""
    entry = geography["river"]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    beds = [(place.year(age["until"]), bed(age, river, entry["between"])) for age in entry["ages"]]
    basins = [(rough(place.area(b["area"]), 2, 60), place.year(b["from"]), place.year(b["to"])) for b in entry["basins"]]
    rest = whole.difference(river.buffer(1))
    first = place.here().first
    turns = sorted({year for year, _ in beds} | {y for _, start, end in basins for y in (start, end)} | {entry["ponds_from"]})
    turns = [t for t in turns if t > first]
    ages = []
    for at, then in zip([first, *turns], turns, strict=False):
        main = next((shape for until, shape in beds if at < until), river)
        parts = [main, *(shape for shape, start, end in basins if start <= at < end)]
        if at >= entry["ponds_from"]:
            parts.append(rest)
        ages.append((then - 1, shapely.union_all(parts).intersection(window)))
    return Waters(whole, ages)
