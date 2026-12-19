"""The houses of Hangzhou before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The huts of Kuahuqiao stand on posts under thatch. The early towns are of timber and rammed earth. From the Wuyue
kingdom on a house of the town is a house of the lower Yangtze: timber and brick around a small court, with whitewashed
or grey walls under dark tiles, and often an upper storey. The lots lie between today's lanes, which inside the old
walls mostly follow the old ones. Villages and farms follow Beijing's rules (beijing/fabric.py).
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.beijing import fabric as beijing
from atlas.derivations.beijing.fabric import lanes
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.madrid.fabric import outward
from atlas.derivations.xian.fabric import built
from atlas.importers.osm import Feature

# The fall of the Song, Zhang Shicheng's new walls, the Taiping war, and the 1950s: houses changed with each.
TURNS = (1276, 1359, 1861, 1955)
LOT, PALACE = 320, 1200
LASTS = (90, 260)
# Before about this year houses were of rammed earth and timber under thatch or tiles, after it of timber and brick.
BRICK = 900
# Farms among the fields: from and until when, how many, and the length of their sides.
FARMS = (((-300, 600, 1276, 1400), 120, (9, 14)), ((900, 1500, 1930, 1990), 360, (10, 16)))


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "hut":
        # A house on posts above the wet ground, under a steep roof of reeds.
        return roofed(Building(shape, "hut", rng.uniform(3.6, 4.6), start, end, seed=seed), 0.8)
    if style == "palace":
        return roofed(Building(beijing_court(shape, 8, throw < 0.7), "siheyuan", rng.uniform(6.5, 10), start, end, seed=seed), 0.5)
    if style == "early" or start < BRICK:
        return beijing.house("rammed", shape, start, end, rng)
    # Whitewashed walls or grey brick under dark tiles, a third of the houses with an upper storey.
    kind = "yashiki" if throw < 0.45 else "siheyuan"
    high = rng.uniform(6.2, 7.6) if rng.random() < 0.33 else rng.uniform(3.8, 4.8)
    return roofed(Building(beijing_court(shape, 4.5, rng.random() < 0.45), kind, high, start, end, seed=seed), 0.5)


def beijing_court(shape: shapely.Polygon, depth: float, around: bool) -> shapely.Polygon:
    """The house around a court where the lot is large enough, else the whole lot."""
    return courtyard(shape, depth) if around and shape.area > 160 else shape


def ancient(geography: dict, closed: BaseGeometry, seed: int = 893) -> list[Building]:
    """Kuahuqiao, the early towns and the cities of the Wuyue and the Song, which keep to their own drawn areas."""
    return _laid(geography["ancient"], closed, geography["gardens"], TURNS[:1], seed)


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 1359) -> list[Building]:
    """The quarters since the Yuan, between today's lanes."""
    found = quarters(geography["towns"], lot=LOT)
    lanes_ = lanes(features, shapely.union_all([q.area for q in found]), half=2.2)
    return _laid(geography["towns"], shapely.union_all([closed, lanes_]), geography["gardens"], TURNS[1:], seed, geography)


def _laid(entries: list[dict], closed: BaseGeometry, gardens: list[dict], turns: tuple[int, ...], seed: int, geography: dict | None = None) -> list[Building]:
    """The houses of the quarters. A quarter with `outward` fills from the quarters before it and along the hand-drawn roads,
    so that its edge is ragged and thins into the fields (madrid/fabric.py); the others fill at random."""
    styles = {entry["name"]: entry.get("style", "town") for entry in entries}
    found = built(quarters(entries, lot=LOT))
    suburbs = {entry["name"] for entry in entries if "outward" in entry}
    grow = outward(geography, found) if geography is not None and suburbs else None

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    def ranks(quarter: Quarter, pieces: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        return grow(quarter, pieces, rng) if quarter.name in suburbs else rng.random(len(pieces))

    return laid_out(found, closed, gardens, build, turns=turns, rng=np.random.default_rng(seed), lot=LOT, block=2600, lasts=LASTS,
                    ranks=ranks if grow is not None else None)


def villages(geography: dict, closed: BaseGeometry, features: list[Feature], seed: int = 1420) -> list[Building]:
    """Villages at the places that keep their names, by Beijing's rules, with the houses of the lower Yangtze."""
    made = beijing.villages(geography, closed, features, seed)
    rng = np.random.default_rng(seed)
    return [house("town", b.shape, b.start, b.end, rng) if b.start >= BRICK else b for b in made]


def country(water: BaseGeometry, near: BaseGeometry) -> list[Building]:
    """Farms among the rice fields around the city."""
    out = []
    rng = np.random.default_rng(1138)
    for farm in farms(water, near, FARMS, seed=1138):
        out.append(farm if farm.start < BRICK else house("town", farm.shape, farm.start, farm.end, rng))
    return out
