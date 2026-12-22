"""The sea, the lagoon, the Perfume River and the canals of Huế in every age.

Today's sea is OpenStreetMap's coastline, and the lagoon, the rivers and the lakes are its water areas. Earlier water is
today's without what was still land (`dry` in content/hue/geography.yaml) and with what is no more (`wet`): the mouths of
the lagoon, which opened and closed, the river beds that the citadel was built over, and the canals dug around it.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import channel, rough
from atlas.derivations.city import ground, place, shores
from atlas.derivations.city.shores import Waters
from atlas.derivations.hanoi.river import Lake
from atlas.importers.osm import Feature

# Smaller water of today is tanks and fish ponds, which would show as specks.
SMALLEST = 1500
# The rivers that flow, and are not the lagoon or a lake.
FLOWING = ("river", "canal", "stream")
# Years at which ponds that the city filled are taken off the map, so that not every pond needs a picture of its own.
STEPS = (1900, 1930, 1960, 1980, 1995, 2005, 2015, 2020)


@dataclass
class Change:
    """Water that is there in some years only: today's that was land, or a bed that is dry today."""

    shape: BaseGeometry
    start: int
    end: int
    wet: bool


def _window() -> BaseGeometry:
    return shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)


def named(features: list[Feature]) -> list[Feature]:
    """The features, with basins that have a name as lakes. The map calls the lakes of the emperors' tombs basins, which are left out elsewhere."""
    return [replace(f, tags={**f.tags, "water": "lake"}) if f.tags.get("water") == "basin" and f.tags.get("name") else f for f in features]


def today(features: list[Feature], inland: list, surface: ground.Ground) -> tuple[BaseGeometry, BaseGeometry, BaseGeometry]:
    """The sea with the lagoon, the rivers, and all water of today that is large enough to read as water."""
    sea = shores.sea(features, inland, surface)
    shapes = [(f.tags.get("water"), shapely.make_valid(place.plane(f.shape)).intersection(_window())) for f in features
              if f.tags.get("natural") == "water" and f.shape.geom_type.endswith("Polygon")]
    salt = shapely.union_all([sea, *(s for kind, s in shapes if kind == "lagoon")]).buffer(2).buffer(-2)
    rivers = shapely.union_all([s for kind, s in shapes if kind in FLOWING]).buffer(2).buffer(-2).difference(salt)
    whole = shapely.union_all([salt, rivers, *(p for p in inland if p.area > SMALLEST)])
    return salt, rivers, shores.without_specks(whole.intersection(_window()).buffer(2).buffer(-2))


def changes(geography: dict, features: list[Feature], whole: BaseGeometry) -> list[Change]:
    by_id = {f.id: f for f in features if f.shape.geom_type.endswith("Polygon")}
    walls = {w["name"]: w for w in geography["walls"]}
    out = []
    for entry in geography["waters"]["dry"]:
        if missing := [i for i in entry.get("osm", []) if i not in by_id]:
            raise ValueError(f"OpenStreetMap has no water {', '.join(missing)}")
        shape = whole
        if "osm" in entry:
            shape = shapely.union_all([shapely.make_valid(place.plane(by_id[i].shape)) for i in entry["osm"]]).buffer(4).intersection(whole)
        if "area" in entry:
            shape = shape.intersection(place.area(entry["area"]))
        if "within" in entry:
            shape = shape.intersection(place.area(walls[entry["within"]]["points"]))
        if "around" in entry:
            inside = place.area(walls[entry["around"]]["points"])
            shape = shape.intersection(inside.buffer(entry["out"]).difference(inside.buffer(-20)))
        out.append(Change(shape, place.year(entry["from"]), place.year(entry["to"]), wet=False))
    for entry in geography["waters"]["wet"]:
        shape = channel([[*p, entry["width"]] for p in entry["line"]]) if "line" in entry else rough(place.area(entry["area"]), 20, 200)
        out.append(Change(shape, place.year(entry["from"]), place.year(entry["to"]), wet=True))
    return out


def ages(whole: BaseGeometry, made: list[Change], ponds: list[Lake]) -> Waters:
    """Today's water, and the water until each year in which some of it came or went."""
    first = place.here().first
    steps = {s for s in STEPS if any(p.end >= s for p in ponds)}
    turns = sorted({year for c in made for year in (c.start, c.end) if first < year < place.NOW} | steps | {p.start for p in ponds if p.start > first})
    out = []
    for turn in turns:
        # The water in the years up to `turn`, which is the first year of what changed.
        until = turn - 1
        dry = shapely.union_all([c.shape.buffer(3) for c in made if not c.wet and c.start <= until < c.end] or [shapely.Polygon()])
        wet = [c.shape for c in made if c.wet and c.start <= until < c.end]
        # A pond is there until the last of the turns before its end.
        small = [p.shape for p in ponds if p.start <= until < p.end]
        out.append((until, shapely.union_all([whole.difference(dry).buffer(-2).buffer(2), *wet, *small]).intersection(_window())))
    return Waters(whole, out)
