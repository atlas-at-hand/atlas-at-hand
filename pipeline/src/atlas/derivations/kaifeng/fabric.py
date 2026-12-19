"""The houses of Kaifeng before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Each city that the Yellow River buried has its quarters in `ancient`, and their houses end with the flood or the sack
that ended the city: 225 BCE, 1127, 1233 and 1642. The Qing city built on the silt from 1662 has its quarters in
`towns`, as Xi'an's walled city has. The houses look as Xi'an's of the same ages do.

A lot fills sooner the nearer it lies to a street, a canal or a gate (a quarter's `heart`), so a quarter thins out
towards its corners, and the suburbs along the roads out of the gates thin out with the distance from them.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.beijing.fabric import lanes
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.xian import fabric as xian
from atlas.importers.osm import Feature

# The Qin flood, the Jurchen sack, the Mongol siege and the flood of 1642: houses ended or changed with each.
TURNS = (-225, 1127, 1233, 1642)
# Farms among the fields: from and until when, how many, and the length of their sides. Few stood on the silt in the
# years after 1642.
FARMS = (((-749, -400, 1100, 1642), 400, (10, 16)), ((1660, 1750, 1930, 1990), 400, (12, 20)))
# How far from its heart a lot is as late to fill as chance can make it, unless a quarter gives its own `reach`.
REACH = 700.0
# How much the distance to the heart counts against chance, unless a quarter gives its own `near`.
NEAR = 0.6


def hearts(geography: dict, start: int, end: int) -> BaseGeometry:
    """The streets and canals that houses crowded along between two years. A moat is not one, since houses kept off the
    foot of a wall."""
    def then(item: dict) -> bool:
        return place.year(item["from"]) <= end and place.year(item.get("to", "now")) >= start

    return shapely.union_all([*(place.line(s["points"]) for s in geography["streets"] if then(s)),
                              *(place.line(e["points"]) for e in geography["waters"]["entries"]
                                if "points" in e and then(e) and not e["name"].startswith("Moat"))])


def ranked(entries: list[dict], geography: dict) -> Callable[[Quarter, list[shapely.Polygon], np.random.Generator], np.ndarray]:
    """The ranks of a quarter's lots: chance, and the distance to the quarter's `heart` (its gates, the line it follows
    or its `streets`) or else to the streets and canals of its years, over its `reach`, weighed by its `near`. A suburb
    with a `road` adds the distance from it over `across`. Quarters that say `even` fill by chance alone."""
    by_name = {entry["name"]: entry for entry in entries}
    own, roads = {}, {}
    for entry in entries:
        if "heart" in entry:
            spots = [place.spot(p) for p in entry["heart"]]
            own[entry["name"]] = shapely.MultiPoint(spots) if entry.get("gates") or len(spots) == 1 else place.line(entry["heart"])
        if "streets" in entry:
            own[entry["name"]] = shapely.MultiLineString([[place.spot(p) for p in street] for street in entry["streets"]])
        if "road" in entry:
            roads[entry["name"]] = place.line(entry["road"])

    def ranks(quarter: Quarter, pieces: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        entry = by_name[quarter.name]
        chance = rng.random(len(pieces))
        if entry.get("even") or not pieces:
            return chance
        middles = shapely.points([p.representative_point().coords[0] for p in pieces])
        if quarter.name not in own:
            own[quarter.name] = hearts(geography, int(quarter.years[0]), int(quarter.years[-1]))
        heart = own[quarter.name]
        far = shapely.distance(middles, heart) / entry.get("reach", REACH)
        if quarter.name in roads:
            # Along a road out of a gate, the houses also thin out away from the road.
            far = far + shapely.distance(middles, roads[quarter.name]) / entry["across"]
        near = entry.get("near", NEAR)
        return (1 - near) * chance + near * np.minimum(far, 1.0)

    return ranks


def ancient(geography: dict, closed: BaseGeometry, seed: int = 960) -> list[Building]:
    """The quarters of Daliang, the county town, Bianzhou, the Song capital and the suburbs of each, and the Jin, Yuan
    and Ming cities."""
    styles = {e["name"]: e["style"] for e in geography["ancient"]}

    def build(quarter: Quarter, shape, start: int, end: int, rng: np.random.Generator) -> Building:
        return xian.house(styles[quarter.name], shape, start, end, rng)

    # Cities of different ages on the same ground are `layer`s of their own, since a place belongs to the first quarter
    # of a layer that holds it.
    layers: dict[str, list[dict]] = {}
    for entry in geography["ancient"]:
        layers.setdefault(entry.get("layer", "song"), []).append(entry)
    rng = np.random.default_rng(seed)
    return [house for entries in layers.values()
            for house in laid_out(xian.built(quarters(entries)), closed, geography["gardens"], build, turns=TURNS, rng=rng, lot=520, block=4000,
                                  lasts=xian.LASTS, ranks=ranked(entries, geography))]


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, open_now: BaseGeometry, seed: int = 1662) -> list[Building]:
    """The quarters since the Qing rebuilt the city in 1662, between today's lanes as Xi'an's (xian/fabric.py)."""
    entries = geography["towns"]
    styles = {entry["name"]: entry["style"] for entry in entries}
    stays = {entry["name"] for entry in entries if entry.get("stays")}
    found = xian.built(quarters(entries, lot=420))
    lanes_ = lanes(features, shapely.union_all([q.area for q in found]))
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        # Today's outlines miss some small houses of the lanes of the old city. Where none is mapped, an older one stays.
        if quarter.name in stays and end >= quarter.years[-1] and not open_now.intersects(shape):
            end = place.NOW
        return xian.house(styles[quarter.name], shape, start, end, rng)

    return laid_out(found, shapely.union_all([closed, lanes_]), geography["gardens"], build, turns=xian.TURNS[2:], rng=np.random.default_rng(seed),
                    lot=420, block=3000, lasts=xian.LASTS, ranks=ranked(entries, geography))


def country(water: BaseGeometry, near: BaseGeometry) -> list[Building]:
    """Farms around the city, of rammed earth, and of grey brick in the last centuries."""
    out = []
    for farm in farms(water, near, FARMS, seed=1642):
        farm.kind = "rammed" if farm.start < 1600 else "siheyuan"
        out.append(farm)
    return out
