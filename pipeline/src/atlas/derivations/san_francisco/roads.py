"""The freeways around the Golden Gate with the years they opened.

The years are those in which most of each road inside the city's square opened, from the articles on them, and can be a few
years off for a single stretch. The ground they took is cleared by the same code as in Los Angeles (los_angeles/roads.py).
The Embarcadero Freeway and the old end of the Central Freeway, which are gone, are landmarks. The great bridges are too,
so no road is drawn on the water.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters


def year(tags: dict[str, str], at: shapely.Point) -> int | None:
    """The year a carriageway opened, by its number and where it lies."""
    refs = set(tags.get("ref", "").replace(" ", "").split(";"))
    if at.y > 3000 and at.x < 0:
        # Marin: the road from the bridge over the hills.
        return 1937
    if at.x > 5500:
        if "I880" in refs:
            # The road around West Oakland took the place of the Cypress Viaduct, which fell in 1989.
            return 1998 if at.y > 1200 else 1950
        if "I980" in refs:
            return 1985
        if "CA24" in refs:
            return 1969
        if "I580" in refs and "I80" not in refs:
            return 1966
        return 1937
    if "I280" in refs:
        # The northern end by Mission Bay came last.
        return 1973 if at.y > -4200 else 1966
    if "I80" in refs:
        return 1955 if at.x < 2400 else 1936
    if "US101" in refs or "CA1" in refs:
        if at.y > 500:
            # The road to the Golden Gate Bridge across the Presidio.
            return 1937
        return 1959 if at.y > -2350 else 1951
    if "I380" in refs or at.y < -10_000:
        return 1970
    return 1957


def off_water(way: dict, water: BaseGeometry) -> list[dict]:
    """The pieces of a road that lie on land."""
    rest = shapely.LineString(way["points"]).difference(water)
    return [{**way, "points": [list(p) for p in line.coords]} for line in shapely.get_parts(rest) if line.geom_type == "LineString" and line.length > 15]


def wharf(entry: dict, ages: Waters) -> list[dict]:
    """A wharf in pieces, each until its water was filled."""
    begun, gone = place.year(entry["from"]), place.year(entry["to"])
    # The water after each age, for the ages that the wharf saw end.
    shapes = [shape for _, shape in ages.ages]
    ends = [(until, shapes[i + 1] if i + 1 < len(shapes) else ages.today) for i, (until, _) in enumerate(ages.ages) if begun < until < gone]
    rest, out = place.line(entry["line"]), []
    near = shapely.box(*rest.buffer(60).bounds)
    # It begins at the shore of its first year.
    rest = rest.intersection(ages.before(begun + 1).intersection(near).buffer(12))

    def add(shape: BaseGeometry, until: int) -> None:
        out.extend({**entry, "to": until, "shape": line} for line in shapely.get_parts(shape) if line.geom_type == "LineString" and line.length > 12)
    for until, after in ends:
        after = after.intersection(near)
        # A little of the next piece stays, so that no gap opens between the wharf and the new shore.
        add(rest.difference(after.buffer(2)), until)
        rest = rest.intersection(after.buffer(8))
    add(rest, gone)
    return out
