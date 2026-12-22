"""The sea at Ephesus in every age: the bay that the Küçük Menderes, the ancient Cayster, filled with silt.

content/ephesus/geography.yaml says for each age where the land ended, as a line from the coast in the south to the hills in
the north. West of it, ground that is low today was water, so that the hills give the bay its shores. The river passed the
city's harbour about the time of Augustus, and the city dredged the basin and its canal for many centuries more. The ground
is today's, since nobody can say how deep the silt lies everywhere (derivations/troy/water.py does the same).
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.derivations.troy.water import _whole, beds, levelled, low
from atlas.importers.osm import Feature

__all__ = ["SMALLEST", "ages", "bay", "beds", "harbour", "lakes", "levelled", "streams"]

# Smaller water of today is a pool, not a lake.
SMALLEST = 3000
# How far north the bay's low side valleys reach.
NORTH = 8300


def bay(geography: dict, heights: ground.Ground) -> list[tuple[int, BaseGeometry]]:
    """The bay until each year of the geography."""
    out = []
    for age in geography["bay"]:
        front = [place.spot(p) for p in age["front"]]
        top = max(NORTH, front[-1][1])
        west = shapely.make_valid(shapely.Polygon([*front, (front[-1][0], top), (-place.HALF, top), (-place.HALF, front[0][1])]))
        out.append((place.year(age["until"]), low(heights, rough(west, 60, 900), age["below"])))
    return out


def outlines(features: list[Feature], names: set[str]) -> dict[str, BaseGeometry]:
    """The areas of the map with these ids."""
    found = {f.id: place.plane(f.shape) for f in features if f.id in names and f.shape.geom_type.endswith("Polygon")}
    if missing := names - set(found):
        raise ValueError(f"no area {', '.join(sorted(missing))} in the map")
    return found


def harbour(geography: dict, features: list[Feature]) -> tuple[BaseGeometry, int]:
    """The basin with its canal and the channel on to the sea, and the year in which reeds had closed them."""
    entry = geography["harbour"]
    basin = outlines(features, {entry["osm"]})[entry["osm"]]
    return basin.union(place.line(entry["channel"]).buffer(entry["width"] / 2)), place.year(entry["until"])


def lakes(geography: dict, features: list[Feature]) -> BaseGeometry:
    return shapely.union_all(list(outlines(features, set(geography["lakes"])).values()))


def streams(geography: dict, features: list[Feature]) -> tuple[BaseGeometry, BaseGeometry]:
    """Today's streams, and those before engineers led the river straight to the sea: its bed above that place and its old arm."""
    today = shapely.union_all(list(beds(features, geography["rivers"]).values()))
    x, y = place.spot(geography["regulated"])
    # Everything that the map has below that place, on the plain north of the old arm, is the channel of 1934.
    below = shapely.box(-place.HALF, 2700, x, y + 300)
    arm = rough(place.line(geography["old_river"]["points"]).buffer(geography["old_river"]["width"] / 2), 8, 200)
    return today, today.difference(below).union(arm)


def ages(geography: dict, sea: BaseGeometry, still: BaseGeometry, features: list[Feature], heights: ground.Ground) -> Waters:
    """Today's water, and the whole water until each year in which the shore is drawn anew. `still` is today's lakes and ponds."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    new, old = streams(geography, features)
    basin, closed = harbour(geography, features)
    pools, led = lakes(geography, features), place.year(geography["old_river"]["until"])
    bays = bay(geography, heights)
    found = []
    for until in sorted({u for u, _ in bays} | {closed, led}):
        parts = [sea, pools, old]
        if held := [shape for u, shape in bays if until <= u]:
            parts.append(held[0])
        if until <= closed:
            parts.append(basin)
        found.append((until, _whole(parts).intersection(window)))
    return Waters(_whole([sea, still, new]).intersection(window), found)
