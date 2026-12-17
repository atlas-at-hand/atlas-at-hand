"""The houses of Seoul before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Amsa is a village of round pit houses by the Han. In the Baekje towns of Pungnap and Mongchon most houses were sunk
into the ground under thatch, with a few halls under tiles. In Hanyang a house was a hanok: rooms around a yard, of
timber and earth, under grey tiles (giwa) for those who could pay for them and under rice straw (choga) for the
others. The share of tiled roofs in each quarter and year is a guess written in the geography (`tiles`). The lanes of
Hanyang are mostly today's, so lots lie between them. In the colonial years Japanese settlers built wooden houses
south of the Cheonggyecheon, and after the Korean War refugees built shacks on the hills.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.beijing.fabric import _village, lanes
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import box_around, courtyard
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.xian.fabric import banpo, built
from atlas.importers.osm import Feature

# The fall of Hanseong in 475, the Imjin War, and the Korean War: houses changed with each.
TURNS = (475, 1592, 1950)
LOT = 300
# A house of timber and earth lasted long, if it did not burn: after about this many years another one stands on the lot.
LASTS = (120, 320)
# Farms among the fields, thatched: from and until when, how many, and the length of their sides.
FARMS = (((-300, 300, 450, 700), 160, (8, 13)), ((900, 1500, 1930, 1980), 420, (9, 15)))
# Villages lie along these roads and streams, if one is this close to the place that keeps the village's name.
ROADS = {"trunk", "primary", "secondary", "tertiary"}
STREAMS = {"river", "canal", "stream"}


def ancient(geography: dict, closed: BaseGeometry, seed: int = 475) -> list[Building]:
    """Amsa, the Baekje towns, and Namgyeong of the Goryeo."""
    entries = [e for e in geography["ancient"] if e["style"] != "amsa"]
    styles = {e["name"]: e["style"] for e in entries}

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    made = laid_out(built(quarters(entries, lot=LOT)), closed, [], build, turns=TURNS[:1], rng=np.random.default_rng(seed), lot=LOT, block=3000, lasts=LASTS)
    # Amsa has no large house on its square, as Banpo has.
    huts = [hut for e in geography["ancient"] if e["style"] == "amsa" for hut in banpo(e, seed=4000)[:-1]]
    return [*made, *huts]


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 1394) -> list[Building]:
    """The quarters of Hanyang and the towns outside its gates since 1394."""
    styles = {entry["name"]: entry.get("style", "hanok") for entry in geography["towns"]}
    tiles = {entry["name"]: np.array([[place.year(y), share] for y, share in entry["tiles"]], float) for entry in geography["towns"]}
    found = built(quarters(geography["towns"], lot=LOT))
    lanes_ = lanes(features, shapely.union_all([q.area for q in found]), half=2.2)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        share = float(np.interp(start, tiles[quarter.name][:, 0], tiles[quarter.name][:, 1]))
        return house(styles[quarter.name], shape, start, end, rng, share)

    return laid_out(found, shapely.union_all([closed, lanes_]), geography["gardens"], build, turns=TURNS[1:], rng=np.random.default_rng(seed), lot=LOT, block=2600, lasts=LASTS)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, tiled: float = 0.3) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "baekje":
        # Pit houses under thatch, and now and then a hall of timber under tiles.
        if throw < 0.88:
            return cottage(shape, start, end, rng, deep=rng.uniform(5, 7), high=rng.uniform(1.4, 2.0))
        return roofed(Building(_ell(shape, rng), "rammed", rng.uniform(4, 6), start, end, seed=seed), 0.5)
    if style == "palace":
        # Halls and galleries of a palace or an office around their courts, under tiles.
        wing = min(12.0, max(7.0, shape.area**0.5 / 5))
        return roofed(Building(courtyard(shape, wing) if throw < 0.7 else shape, "siheyuan", rng.uniform(6, 9), start, end, seed=seed), 0.5)
    if style == "japanese" and start >= 1885:
        # Wooden houses and shops of the settlers, of two storeys along the street, as Tokyo's of the same years.
        return roofed(Building(_inset(shape, 1.0) if shape.area > 120 else shape, "mokuzo", rng.uniform(6.5, 8.5), start, end, seed=seed), 0.5)
    if style == "shacks" and start >= 1950:
        # Shacks of refugees on the hills, of blocks and boards under slate and tin.
        return roofed(Building(_shrunk(shape, rng, 0.6, 0.7), "mudbrick", rng.uniform(2.6, 3.4), start, end, seed=seed, paved=False), 0.25)
    if style == "market":
        # The licensed shops along Jongno, in long rows under tiles.
        return roofed(Building(shape, "siheyuan", rng.uniform(4.2, 5.6), start, end, seed=seed), 0.42)
    if rng.random() < tiled:
        # A hanok under tiles, its rooms around the yard: in the shape of an L, a U or a ring.
        form = courtyard(shape, 4.2) if shape.area > 380 and throw < 0.45 else _ell(shape, rng)
        return roofed(Building(form, "siheyuan", rng.uniform(3.8, 5.0) if throw < 0.94 else rng.uniform(6.5, 8), start, end, seed=seed), 0.5)
    # A hanok under rice straw, smaller, with a yard and a vegetable garden beside it.
    return cottage(shape, start, end, rng)


def cottage(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, deep: float | None = None, high: float | None = None) -> Building:
    """A thatched house along the back of its lot, as long as most of it and a room deep."""
    form = _shrunk(shape, rng, rng.uniform(0.6, 0.8), deep)
    return roofed(Building(form, "hut", high or rng.uniform(2.5, 3.1), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.62)


def _inset(shape: shapely.Polygon, by: float) -> shapely.Polygon:
    """The lot `by` metres in from its edges, or its largest piece where that splits it, or the lot where nothing is left."""
    pieces = [p for p in shapely.get_parts(shape.buffer(-by, join_style="mitre")) if p.area > 12]
    return max(pieces, key=lambda p: p.area) if pieces else shape


def _shrunk(shape: shapely.Polygon, rng: np.random.Generator, long: float, deep: float | None) -> shapely.Polygon:
    """A rectangle in the lot along its longer side, `long` of its length, `deep` metres deep, at the back."""
    corners = box_around(shape)
    a, b = corners[1] - corners[0], corners[3] - corners[0]
    along, across = (a, b) if np.hypot(*a) >= np.hypot(*b) else (b, a)
    length, width = np.hypot(*along), np.hypot(*across)
    depth = min(deep or rng.uniform(4.5, 6.0), width * 0.7)
    u, v = along / length, across / width
    start = corners[0] + along * (1 - long) * rng.uniform(0.2, 0.8)
    back = start + across * (width - depth - 1.0)
    ring = [back, back + u * length * long, back + u * length * long + v * depth, back + v * depth]
    form = shapely.geometry.polygon.orient(shapely.Polygon(ring)).intersection(shape)
    return form if form.geom_type == "Polygon" and form.area > 12 else shape


def _ell(shape: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """The lot without one corner, which is the yard: a house in the shape of an L."""
    corners = box_around(shape)
    a, b = corners[1] - corners[0], corners[3] - corners[0]
    corner = int(rng.integers(0, 4))
    at = corners[corner]
    sides = [(a, b), (-a, b), (-a, -b), (a, -b)][corner]
    yard = shapely.Polygon([at, at + sides[0] * 0.58, at + sides[0] * 0.58 + sides[1] * 0.58, at + sides[1] * 0.58])
    form = shape.difference(yard.buffer(0.01))
    if form.geom_type != "Polygon" or form.area < shape.area * 0.45:
        return shape
    return shapely.geometry.polygon.orient(form.simplify(0.3))


def villages(geography: dict, closed: BaseGeometry, features: list[Feature], seed: int = 1600) -> list[Building]:
    """Villages at the places that keep their names, strung along the nearest road or stream, each of its own size and shape."""
    rng = np.random.default_rng(seed)
    lines = [f for f in features if f.shape.geom_type == "LineString" and (f.tags.get("highway") in ROADS or f.tags.get("waterway") in STREAMS)]
    ways, streams = [place.plane(f.shape) for f in lines], [f.tags.get("waterway") in STREAMS for f in lines]
    tree = shapely.STRtree(ways)
    entries, tiled = [], {}
    for entry in geography["villages"]:
        at = shapely.Point(place.spot(entry["at"]))
        reach = entry["radius"] * float(np.exp(rng.normal(0, 0.35)))
        nearest = int(tree.nearest(at))
        ring = _village(at, reach, ways[nearest], streams[nearest], rng)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), 420))
        tiled[entry["name"]] = entry.get("tiled", 0.12)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house("hanok", shape, start, end, rng, tiled[quarter.name] if start > 1700 else tiled[quarter.name] / 2)

    return laid_out(entries, closed, [], build, turns=TURNS[1:], rng=rng, lot=420, block=2000, lasts=LASTS)


def country(water: BaseGeometry, near: BaseGeometry) -> list[Building]:
    """Thatched farms among the fields around the city."""
    out = []
    for farm in farms(water, near, FARMS, seed=1446):
        farm.kind = "hut"
        out.append(farm)
    return out
