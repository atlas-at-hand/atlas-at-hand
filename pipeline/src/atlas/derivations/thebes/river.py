"""The Nile at Thebes in the bed of each age, with its arms and channels, the harbour of Amenhotep III and the sacred lakes.

Cores drilled around Karnak show that the river covered the place of the temple until about 2520 BCE. Then a rise of
ground fell dry between two arms. The western one, where today's river runs, moved away from the temple as the temple grew
after it, and the eastern one shrank to a channel that was there until Roman times. The lines of both are estimates, as is
that of the arm along the temples of the west bank. All are in content/thebes/geography.yaml.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.river import course, on_land
from atlas.derivations.baghdad.river import dug, today
from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters

__all__ = ["bed", "on_land", "today", "waters"]

# How far beyond their last points the old beds run along today's, in metres.
MEET = 300


def bed(points: list[list[float]], river: BaseGeometry) -> BaseGeometry:
    """The river of an age: its own course near Karnak, and today's bed south of its first point and north of its last."""
    half = place.HALF
    south, north = (place.spot(p[:2])[1] for p in (points[0], points[-1]))
    beyond = river.intersection(shapely.union_all([shapely.box(-half, -half, half, south), shapely.box(-half, north, half, half)]))
    met = [*_across(river, south - MEET, south), *points[1:-1], *_across(river, north, north + MEET)]
    return shapely.union_all([rough(course(met), 9.0, 420), beyond]).buffer(40).buffer(-40)


def _across(river: BaseGeometry, *heights: float) -> list[list[float]]:
    """The middle and the width of today's river at these heights on the map, so that an older bed meets it without a step."""
    half, found = place.HALF, []
    for y in heights:
        parts = shapely.get_parts(river.intersection(shapely.LineString([(-half, y), (half, y)])))
        first, last = min(p.bounds[0] for p in parts), max(p.bounds[2] for p in parts)
        found.append(((first + last) / 2, y, last - first))
    (x, y, _), (u, v, _) = found
    slant = abs(v - y) / float(np.hypot(u - x, v - y))
    lon, lat = place.to_globe(np.array([x, u]), np.array([y, v]))
    return [[float(a), float(b), wide * slant] for a, b, (_, _, wide) in zip(lat, lon, found, strict=True)]


def waters(geography: dict, river: BaseGeometry, whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which the river moved, or an arm, a harbour, a lake or a pond came or went."""
    entry = geography["river"]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    beds = [(place.year(age["until"]), bed(age["points"], river)) for age in entry["ages"]]
    lost = [(rough(course([[*p, c["width"]] for p in c["points"]]), min(6.0, c["width"] / 8), 240), c) for c in entry["canals"]]
    lost += [(rough(place.area(b["area"]), 8, 260), b) for b in entry["basins"]]
    gone = [(shape, place.year(e["from"]), place.year(e["to"])) for shape, e in lost]
    made = dug(geography, whole)
    # Today's other water: pits that filled when the ground water rose, and ponds of our time.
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
