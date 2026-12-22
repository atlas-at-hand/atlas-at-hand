"""The Murghab, the canals of old Merv, and the water of today with the years it came.

The river keeps today's bed at all dates. The canals of the medieval city are drawn by hand (content/merv/geography.yaml). What
OpenStreetMap maps as canals and drains was dug for the Tsar's estate and by the Soviet Union, so it is open from two
years only, and the Karakum Canal from a third.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.damascus import river as strips
from atlas.importers.osm import Feature


def _karakum(feature: Feature, ids: set[str]) -> bool:
    name = " ".join(feature.tags.get(key, "") for key in ("name", "name:en", "name:ru"))
    # The district around it has its name too.
    return feature.id in ids or (feature.tags.get("waterway") == "canal" and any(word in name for word in ("Garagum", "Karakum", "Каракум")))


def parted(features: list[Feature], river: dict) -> tuple[list[Feature], list[Feature], list[Feature]]:
    """The Murghab, the Karakum Canal, and all other water."""
    ids, names = set(river["karakum"]["ids"]), set(river["barada"]["names"])
    old, large, rest = [], [], []
    for f in features:
        named = names & {f.tags.get("name"), f.tags.get("name:en")}
        if _karakum(f, ids):
            large.append(f)
        elif f.tags.get("water") == "river" or f.tags.get("waterway") == "river" or (named and f.tags.get("waterway") != "canal"):
            old.append(f)
        else:
            rest.append(f)
    return old, large, rest


def waters(features: list[Feature], inland: list[shapely.Polygon], geography: dict) -> tuple[Waters, BaseGeometry, list]:
    """The water of each age, the running water of today, and the canals drawn by hand with their years."""
    entry = geography["river"]
    old, large, rest = parted(features, entry)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    murghab, _, _ = strips.today(old, [], entry)
    # The banks of the Karakum Canal are mapped in places, and elsewhere its line gets its width.
    wide = entry["karakum"]["width"] / 2
    karakum = shapely.union_all([place.plane(f.shape).buffer(wide) if f.shape.geom_type.endswith("LineString") else shapely.make_valid(place.plane(f.shape)) for f in large]).intersection(window)
    modern, _, whole = strips.today(rest, inland, entry)
    running = shapely.union_all([murghab, karakum, modern])
    ponds = whole.difference(running.buffer(1))
    hand = strips.canals(geography)

    spans = [(murghab, place.here().first, place.NOW), *hand, (modern, entry["modern_from"], place.NOW),
             (karakum, entry["karakum"]["from"], place.NOW), (ponds, entry["ponds_from"], place.NOW)]
    first = place.here().first
    turns = sorted({first, place.NOW, *(y for _, start, end in spans for y in (start, end) if y > first)})
    ages = [(then - 1, shapely.union_all([s for s, start, end in spans if start <= at < end]).intersection(window))
            for at, then in zip(turns, turns[1:], strict=False) if then < place.NOW]
    return Waters(shapely.union_all([running, ponds]).intersection(window), ages), running, hand
