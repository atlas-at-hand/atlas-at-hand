"""The Tigris at Baghdad, the canals of the caliphs' city, the moat of the round city, and the water that came later.

Today's river and lakes are OpenStreetMap's. content/baghdad/geography.yaml has the canals as lines with widths and
years, drawn by hand, and the places of the lakes and canals that were dug in our time.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import channel, rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Water that is smaller than this, in square metres, is a pool or a basin of plants.
SMALLEST = 4000


def today(features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, BaseGeometry]:
    """The Tigris, and all water of today that is large enough to read as water."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    rivers = [shapely.make_valid(place.plane(f.shape)) for f in features
              if f.tags.get("water") == "river" and f.shape.geom_type.endswith("Polygon")]
    river = shapely.union_all(rivers).intersection(window).buffer(3).buffer(-3)
    return river, shapely.union_all([river, *(p for p in inland if p.area > SMALLEST)])


def circle(at: list[float], radius: float) -> BaseGeometry:
    return shapely.Point(place.spot(at)).buffer(radius, 64)


def moat(geography: dict) -> tuple[BaseGeometry, int, int]:
    """The ditch around the round city, with the years it held water."""
    entry = geography["round"]
    ring = circle(entry["at"], entry["moat"] + entry["ditch"] / 2).difference(circle(entry["at"], entry["moat"] - entry["ditch"] / 2))
    return ring, place.year(entry["from"]), place.year(entry["ditch_until"])


def canals(geography: dict) -> list[tuple[BaseGeometry, int, int]]:
    out = []
    for entry in geography["river"]["canals"]:
        if "along" in entry:
            # A ditch follows its wall closely, so its line is not smoothed.
            shape = _outside(geography, entry["along"], entry["away"]).buffer(entry["width"] / 2, cap_style="flat")
        else:
            shape = channel([[*p, entry["width"]] for p in entry["points"]])
        out.append((rough(shape, min(4.0, entry["width"] / 6), 160), place.year(entry["from"]), place.year(entry["to"])))
    return out


def _outside(geography: dict, name: str, away: float) -> shapely.LineString:
    """The line of a wall moved `away` metres outwards, away from its middle."""
    wall = next(w for w in geography["walls"] if w["name"] == name)
    line = shapely.LineString([place.spot(p) for p in wall["points"]])
    middle = shapely.Point(place.spot(wall["around"]))
    return max((line.offset_curve(d, join_style="round") for d in (away, -away)), key=lambda c: c.distance(middle))


def dug(geography: dict, whole: BaseGeometry) -> list[tuple[BaseGeometry, int]]:
    """Today's lakes and canals that were made in our time, found by a place in each, with the year they were dug."""
    parts = place.polygons(whole)
    out = []
    for entry in geography["river"]["dug"]:
        spots = [shapely.Point(place.spot(at)) for at in entry["at"]]
        found = [p for p in parts if any(p.contains(s) for s in spots)]
        if not found:
            raise ValueError(f"no water of today at {entry['name']}")
        out.append((shapely.union_all(found), place.year(entry["from"])))
    return out


def waters(geography: dict, river: BaseGeometry, whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which a canal, the moat or a lake came or went."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    lines = [*canals(geography), moat(geography)]
    made = dug(geography, whole)
    # Today's other water, without what was dug: old ponds and the low land that the river filled.
    rest = whole.difference(shapely.union_all([river, *(shape for shape, _ in made)]))
    turns = sorted({y for _, start, end in lines for y in (start, end) if y < place.NOW} | {year for _, year in made})
    ages = []
    for at, then in zip(turns, turns[1:], strict=False):
        parts = [river, *(shape for shape, start, end in lines if start <= at < end), *(shape for shape, year in made if year <= at)]
        if at >= geography["river"]["ponds_from"]:
            parts.append(rest)
        ages.append((then - 1, shapely.union_all(parts).intersection(window)))
    # Before the first turn only the river.
    return Waters(whole, [(turns[0] - 1, river), *ages])


def valley(geography: dict) -> BaseGeometry:
    """The land that the river and the canals water."""
    return rough(place.area(geography["valley"]).buffer(300).buffer(-600).buffer(300), 110, 700)

