"""The Nile at Memphis in the bed of each age, with the arm along the desert, the harbours of the pyramids and the lakes.

Until about the time of the Arabs the river ran close to the eastern edge of the city, where a river wall was found. Then it moved
east in steps, to where it is today, three kilometres off. In the Old Kingdom a second arm, the Ahramat Branch, ran along the
foot of the desert past the temples of the pyramids. It shrank and was a channel by the New Kingdom. All lines and years are
estimates, written by hand in content/memphis/geography.yaml.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.river import course, on_land
from atlas.derivations.baghdad.river import dug, today
from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters

__all__ = ["bed", "on_land", "today", "waters"]


def bed(points: list[list[float]]) -> BaseGeometry:
    """The river of an age. It crosses the whole ground, since no part of it is known to have run where today's does."""
    return rough(course(points), 9.0, 420).buffer(40).buffer(-40)


def waters(geography: dict, river: BaseGeometry, whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which the river moved, or an arm, a harbour or a lake came or went."""
    entry = geography["river"]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    beds = [(place.year(age["until"]), bed(age["points"])) for age in entry["ages"]]
    lost = [(rough(course([[*p, c["width"]] for p in c["points"]]), min(6.0, c["width"] / 8), 240), c) for c in entry["canals"]]
    lost += [(rough(place.area(b["area"]), 8, 260), b) for b in entry["basins"]]
    gone = [(shape, place.year(e["from"]), place.year(e["to"])) for shape, e in lost]
    made = dug(geography, whole)
    # Today's other water: canals, and ponds of our time.
    rest = whole.difference(shapely.union_all([river, *(shape for shape, _ in made)]))
    turns = sorted({year for year, _ in beds} | {y for _, start, end in gone for y in (start, end)} | {year for _, year in made} | {entry["ponds_from"]})
    first = place.here().first
    ages = []
    for at, then in zip([first, *(t for t in turns if t > first)], [t for t in turns if t > first], strict=False):
        main = next((shape for until, shape in beds if at < until), river)
        parts = [main, *(shape for shape, start, end in gone if start <= at < end), *(shape for shape, year in made if year <= at)]
        if at >= entry["ponds_from"]:
            parts.append(rest)
        ages.append((then - 1, shapely.union_all(parts).intersection(window)))
    return Waters(whole, ages)
