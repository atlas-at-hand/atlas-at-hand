"""The Euphrates beside Ur in its old bed and in today's, the canals, the harbours and the marsh lakes of each age.

An arm of the Euphrates ran along the west side of the city, and canals led from it. When it moved away, the city died. Today
the river runs 10 km to the north-east, through Nasiriyah. content/ur/geography.yaml says which years and lines are drawn.
Today's river and ponds are OpenStreetMap's.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.river import course
from atlas.derivations.baghdad.river import dug
from atlas.derivations.cairo.river import rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters

# The harbours lie in hollows of the mound. Their water stands near the lowest ground on their edge: this share of it is lower.
LOW = 15


def _canal(entry: dict) -> BaseGeometry:
    return rough(course(_bends([[*p, entry["width"]] for p in entry["points"]])), min(3.0, entry["width"] / 8), 160)


def _bends(points: list[list[float]]) -> list[list[float]]:
    """Points and widths with their corners cut three times, so that the line bends as water does."""
    line = np.array(points, float)
    for _ in range(3):
        cut = np.stack([0.75 * line[:-1] + 0.25 * line[1:], 0.25 * line[:-1] + 0.75 * line[1:]], axis=1).reshape(-1, 3)
        line = np.vstack([line[:1], cut[1:-1], line[-1:]])
    return line.tolist()


def _lake(entry: dict) -> BaseGeometry:
    shape = rough(place.area(entry["area"]).buffer(150).buffer(-350).buffer(200), 60, 420)
    return shape.difference(place.area(entry["but"])) if "but" in entry else shape


def basins(geography: dict) -> BaseGeometry:
    """The two harbours in the walled city."""
    return shapely.union_all([place.area(h["area"]) for h in geography["river"]["harbours"]])


def waters(geography: dict, river: BaseGeometry, whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which the river moved, or a canal, a harbour, a lake or a pond came or went."""
    entry = geography["river"]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    bed, moved = rough(course(_bends(entry["old"]["points"])), 6.0, 260), place.year(entry["old"]["until"])
    lines = [(shape(e), place.year(e["from"]), place.year(e["to"])) for shape, key in ((_canal, "canals"), (_lake, "lakes")) for e in entry[key]]
    lines += [(place.area(h["area"]), place.year(start), place.year(end)) for h in entry["harbours"] for start, end in h["years"]]
    made = dug(geography, whole)
    # Today's other ponds.
    rest = whole.difference(shapely.union_all([river, *(shape for shape, _ in made)]))
    first = place.here().first
    turns = sorted({moved, entry["ponds_from"]} | {y for _, start, end in lines for y in (start, end) if first < y < place.NOW} | {year for _, year in made})
    ages = []
    for at, then in zip([first, *turns], turns, strict=False):
        parts = [bed if at < moved else river, *(shape for shape, start, end in lines if start <= at < end), *(shape for shape, year in made if year <= at)]
        if at >= entry["ponds_from"]:
            parts.append(rest)
        ages.append((then - 1, shapely.union_all(parts).intersection(window)))
    # What was dug by hand and still runs belongs to today's water too.
    still = [shape for shape, _, end in lines if end == place.NOW]
    return Waters(shapely.union_all([whole, *still]).intersection(window), ages)


def floors(geography: dict, heights: ground.Ground) -> list[tuple[BaseGeometry, float]]:
    """Level ground for each harbour, whose hollow is too narrow for the model of heights."""
    out = []
    for entry in geography["river"]["harbours"]:
        shape = place.area(entry["area"])
        ring = shapely.get_coordinates(shape.buffer(30).exterior.segmentize(12))
        out.append((shape.buffer(4), float(np.percentile(heights.at(ring[:, 0], ring[:, 1]), LOW))))
    return out
